from .models import Reservation, ReservationMaterial
from .validators import (
    check_user_conflict,
    check_class_conflict,
    check_venue_conflict,
    get_holiday_name,
    validate_class_grade_compliance,
    validate_venue_status,
)
from apps.materials.models import Material
from apps.reservations.utils import _extract_error_message
from rest_framework.exceptions import ValidationError, APIException
from django.db import transaction
from django.utils import timezone
from apps.activity_logs.services import create_log
from apps.activity_logs.models import ActivityLog
from apps.reservations.models import CalendarSubscriptionToken
from datetime import datetime, timedelta
import uuid
import secrets



@transaction.atomic
def create_reservation(data, *, user=None):
    """
    Cria reserva com validações transacionais.

    SELECT FOR UPDATE garante que reservas concorrentes para o
    mesmo venue/user/class serializem — o segundo espera o
    primeiro terminar antes de checar conflito.

    Também lock nos materiais para evitar available_quantity
    ficar negativo em concorrência.

    Ref: RN-05, RN-06, RN-07, RN-13.
    """
    from apps.classes.models import Class
    from apps.venues.models import Venue

    data = data.copy()
    materials_data = data.pop('materials', [])
    acting_user = user or data.get('user')
    if acting_user is None:
        raise ValidationError('Usuário é obrigatório.')

    # --- Lock do venue (serializa reservas concorrentes no mesmo local) ---
    venue_id = data['venue'].id if hasattr(data['venue'], 'id') else data['venue']
    locked_venue = Venue.objects.select_for_update().get(id=venue_id)
    data['venue'] = locked_venue

    # --- Lock do user (se for diferente do acting_user; caso contrário já está com foco) ---
    user_id = data['user'].id if hasattr(data['user'], 'id') else data['user']
    if user_id != getattr(acting_user, 'id', None):
        from apps.users.models import User
        locked_user = User.objects.select_for_update().get(id=user_id)
        data['user'] = locked_user

    # --- Lock da turma (se existir) ---
    if data.get('class_obj') is not None:
        class_id = data['class_obj'].id if hasattr(data['class_obj'], 'id') else data['class_obj']
        locked_class = Class.objects.select_for_update().get(id=class_id)
        data['class_obj'] = locked_class

    # --- Lock dos materiais (ordem consistente para evitar deadlock) ---
    material_ids = sorted(item['material_id'] for item in materials_data)
    if material_ids:
        locked_materials = {
            str(m.id): m
            for m in Material.objects.select_for_update()
            .filter(id__in=material_ids)
            .order_by('id')
        }
    else:
        locked_materials = {}

    # --- Validações ---
    validate_venue_status(data['venue'])

    if data['reservation_date'].weekday() == 6:
        raise ValidationError('Não é permitido agendar aos domingos.')

    holiday_name = get_holiday_name(data['reservation_date'])
    if holiday_name:
        holiday_override = data.get('holiday_override', False)
        can_override = acting_user.role in ('ADMIN', 'DIRECTOR', 'SUPPORT')
        if not holiday_override:
            from rest_framework import status as drf_status
            from rest_framework.exceptions import APIException

            class HolidayConflict(APIException):
                status_code = drf_status.HTTP_409_CONFLICT

            exc = HolidayConflict(
                detail={
                    'detail': (
                        f'Data é feriado nacional ({holiday_name}).'
                        if not can_override
                        else f'Data é feriado nacional ({holiday_name}). '
                             'Confirme com override_holiday=true.'
                    ),
                    'code': 'HOLIDAY_CONFLICT',
                    'can_override': can_override,
                },
            )
            raise exc

        if not can_override:
            raise ValidationError(
                f'Você não tem permissão para reservar em feriado ({holiday_name}).'
            )
        data['holiday_override'] = True

    # --- Conflitos (agora com lock no lugar) ---
    if check_venue_conflict(
        data['venue'], data['reservation_date'], data['start_time'], data['end_time'],
    ):
        raise ValidationError('Essa quadra já está ocupada nesse horário.')

    if check_user_conflict(
        data['user'], data['reservation_date'], data['start_time'], data['end_time'],
    ):
        raise ValidationError('Você já possui uma reserva nesse horário.')

    if data.get('class_obj') and check_class_conflict(
        data['class_obj'],
        data['reservation_date'],
        data['start_time'],
        data['end_time'],
    ):
        raise ValidationError('Essa turma já possui reserva nesse horário.')

    validate_class_grade_compliance(
        data.get('class_obj'),
        data['reservation_date'],
        data['start_time'],
        data['end_time'],
        is_extra=data.get('is_extra', False),
    )

    # --- Cria reserva ---
    reservation = Reservation.objects.create(**data)

    # --- Materiais (usando os lockeados) ---
    for item in materials_data:
        material = locked_materials.get(str(item['material_id']))
        if material is None:
            raise ValidationError(f'Material não encontrado: {item["material_id"]}')

        quantity = item['quantity']
        if material.available_quantity < quantity:
            raise ValidationError(
                f'Estoque insuficiente para {material.name} '
                f'(disponível: {material.available_quantity}, pedido: {quantity}).'
            )

        ReservationMaterial.objects.create(
            reservation=reservation, material=material, quantity=quantity,
        )
        material.available_quantity -= quantity
        material.save(update_fields=['available_quantity', 'updated_at'])

        create_log(
            user=acting_user,
            action_type=ActivityLog.ActionChoices.USE,
            entity_type=ActivityLog.EntityChoices.MATERIAL,
            entity_id=str(material.id),
            description=f'{acting_user.name} reservou {quantity} de {material.name}',
            icon='📦',
        )

    create_log(
        user=acting_user,
        action_type=ActivityLog.ActionChoices.CREATE,
        entity_type=ActivityLog.EntityChoices.RESERVATION,
        entity_id=reservation.id,
        description=(
            f'{acting_user.name} criou uma reserva em {data["venue"].name}'
            + (f' (feriado override: {holiday_name})' if data.get('holiday_override') else '')
        ),
        icon='✅',
    )

    return reservation


@transaction.atomic
def cancel_reservation(reservation, user, *, reason='MANUAL'):
    """
    Cancela uma reserva individual. Terminal — não pode ser reativada.

    - Devolve materiais ao inventário (return_status=AUTO)
    - Marca cancel_reason
    - Registra ActivityLog(RETURN, MATERIAL) por material
    - Registra ActivityLog(CANCEL, RESERVATION)

    Permissão NÃO é checada aqui — é responsabilidade do caller
    (view). Este service é "trusted".

    Ref: RF-RES-12, RN-08, RN-14.
    """
    now = timezone.now()

    if reservation.status == Reservation.StatusChoices.CANCELED:
        raise ValidationError('Essa reserva já foi cancelada.')

    if reservation.status == Reservation.StatusChoices.DONE:
        raise ValidationError(
            'Reserva já foi concluída e não pode ser cancelada.'
        )

    end_datetime = timezone.make_aware(
        datetime.combine(reservation.reservation_date, reservation.end_time)
    )

    if now > end_datetime:
        raise ValidationError(
            'Não é possível cancelar uma reserva já finalizada.'
        )

    # Devolve materiais ao inventário
    reservation_materials = (
        ReservationMaterial.objects
        .select_for_update()
        .filter(reservation=reservation)
    )

    for rm in reservation_materials:
        material = rm.material
        material.available_quantity += rm.quantity
        material.save(update_fields=['available_quantity', 'updated_at'])

        rm.return_status = ReservationMaterial.ReturnStatus.AUTO
        rm.returned_at = now
        rm.save(update_fields=['return_status', 'returned_at'])

        create_log(
            user=user,
            action_type=ActivityLog.ActionChoices.RETURN,
            entity_type=ActivityLog.EntityChoices.MATERIAL,
            entity_id=str(material.id),
            description=(
                f'{user.name} devolveu {rm.quantity} de {material.name} '
                '(cancelamento de reserva)'
            ),
            icon='📦',
        )

    reservation.status = Reservation.StatusChoices.CANCELED
    reservation.cancel_reason = reason
    reservation.save(update_fields=['status', 'cancel_reason', 'updated_at'])

    create_log(
        user=user,
        action_type=ActivityLog.ActionChoices.CANCEL,
        entity_type=ActivityLog.EntityChoices.RESERVATION,
        entity_id=reservation.id,
        description=(
            f'{user.name} cancelou reserva em {reservation.venue.name} '
            f'(motivo: {reason})'
        ),
        icon='❌',
    )

    return reservation


@transaction.atomic
def cancel_series(recurrence_group, from_date, user, *, reason='SERIES_CANCELED'):
    """
    Cancela todas as reservas SCHEDULED do grupo com
    reservation_date >= from_date.

    - Per-reservation errors são capturados (não interrompem a série)
    - Materiais devolvidos via cancel_reservation (return_status=AUTO)
    - Ref: RF-RES-13, RN-26, CA-RES-10.

    Returns:
        {
            'recurrence_group': str(uuid),
            'cancelled_count': int,
            'cancelled': [{'id', 'reservation_date'}, ...],
        }
    """
    reservations = (
        Reservation.objects
        .select_for_update()
        .filter(
            recurrence_group=recurrence_group,
            reservation_date__gte=from_date,
            status=Reservation.StatusChoices.SCHEDULED,
        )
        .select_related('venue')
        .order_by('reservation_date')
    )

    cancelled = []

    for r in reservations:
        try:
            cancel_reservation(r, user, reason=reason)
            cancelled.append({
                'id': str(r.id),
                'reservation_date': r.reservation_date.isoformat(),
            })
        except ValidationError:
            # Reserva pode ter sido cancelada em paralelo; segue
            pass

    return {
        'recurrence_group': str(recurrence_group),
        'cancelled_count': len(cancelled),
        'cancelled': cancelled,
    }


def bulk_create_reservations(
    *,
    class_obj,
    venue,
    start_date,
    end_date,
    acting_user,
    target_user,
):
    """
    Gera reservas em lote para todas as ocorrências da turma no intervalo.

    Regras (SRS):
    - Só cria para datas que batem com class_obj.class_days
    - Pula feriados com aviso (mesmo para ADMIN — RN-21)
    - Pula conflitos com aviso
    - is_recurring=True + recurrence_group comum em todas
    - Per-reservation errors não interrompem o lote

    Args:
        class_obj: Class instance
        venue: Venue instance
        start_date, end_date: date objects (inclusive)
        acting_user: User criando (para log/permissão)
        target_user: User que será dono das reservas

    Returns:
        {
            'recurrence_group': str(uuid),
            'created': [{'id', 'reservation_date'}, ...],
            'skipped': [{'date', 'reason', 'code'}, ...],
            'summary': {'total_days', 'matching_days', 'created', 'skipped'},
        }

    Ref: RF-RES-11, RN-21, CA-RES-09.
    """
    if start_date > end_date:
        raise ValidationError(
            'start_date deve ser menor ou igual a end_date.'
        )

    if target_user is None:
        raise ValidationError('Usuário é obrigatório.')

    if not target_user.is_active:
        raise ValidationError('Usuário está inativo.')

    weekday_map = {
        0: 'MON', 1: 'TUE', 2: 'WED', 3: 'THU',
        4: 'FRI', 5: 'SAT', 6: 'SUN',
    }

    recurrence_group = uuid.uuid4()
    created = []
    skipped = []
    total_days = (end_date - start_date).days + 1
    matching_days = 0

    current = start_date
    while current <= end_date:
        weekday = weekday_map[current.weekday()]

        if weekday not in class_obj.class_days:
            current += timedelta(days=1)
            continue

        matching_days += 1

        # Feriado → sempre pula (RN-21)
        holiday_name = get_holiday_name(current)
        if holiday_name:
            skipped.append({
                'date': current.isoformat(),
                'reason': f'Feriado: {holiday_name}',
                'code': 'HOLIDAY',
            })
            current += timedelta(days=1)
            continue

        # Tenta criar
        try:
            data = {
                'user': target_user,
                'venue': venue,
                'class_obj': class_obj,
                'reservation_date': current,
                'start_time': class_obj.start_time,
                'end_time': class_obj.end_time,
                'is_extra': False,
                'justification': '',
                'holiday_override': False,
                'is_recurring': True,
                'recurrence_group': recurrence_group,
                'materials': [],
            }
            reservation = create_reservation(data, user=acting_user)
            created.append({
                'id': str(reservation.id),
                'reservation_date': current.isoformat(),
            })
        except (ValidationError, APIException) as exc:
            skipped.append({
                'date': current.isoformat(),
                'reason': _extract_error_message(exc),
                'code': _classify_bulk_error(exc),
            })

        current += timedelta(days=1)

    return {
        'recurrence_group': str(recurrence_group),
        'created': created,
        'skipped': skipped,
        'summary': {
            'total_days': total_days,
            'matching_days': matching_days,
            'created': len(created),
            'skipped': len(skipped),
        },
    }


def _classify_bulk_error(exc):
    msg = _extract_error_message(exc).lower()
    if 'feriado' in msg:
        return 'HOLIDAY'
    if 'ocupada' in msg or 'já possui' in msg:
        return 'CONFLICT'
    if 'bloqueada' in msg or 'disponível' in msg or 'manutenção' in msg:
        return 'VENUE_UNAVAILABLE'
    if 'grade' in msg:
        return 'GRADE'
    return 'OTHER'


def complete_finished_reservations(now=None):
    """
    Avança status de reservas conforme horário atual.

    Regras:
    - SCHEDULED → ONGOING quando start <= now < end
    - SCHEDULED → DONE direto quando start e end já passaram (recuperação
      de task atrasada)
    - ONGOING → DONE quando now >= end
    - Ao marcar DONE: auto-return de materiais PENDING (return_status=AUTO)
    - Ao marcar DONE: ActivityLog(COMPLETE, RESERVATION)
    - Não toca em CANCELED nem DONE

    Ref: RF-RES-15, RN-09, CA-RES-11, CA-RES-12.
    """
    now = now or timezone.now()
    today = now.date()

    candidates = (
        Reservation.objects
        .filter(
            status__in=[
                Reservation.StatusChoices.SCHEDULED,
                Reservation.StatusChoices.ONGOING,
            ],
            reservation_date__lte=today,
        )
        .select_related('venue', 'user')
    )

    started = 0
    completed = 0
    materials_returned = 0

    for r in candidates:
        current_tz = timezone.get_current_timezone()

        start_dt = timezone.make_aware(
            datetime.combine(r.reservation_date, r.start_time),
            current_tz,
        )

        end_dt = timezone.make_aware(
            datetime.combine(r.reservation_date, r.end_time),
            current_tz,
        )

        if r.status == Reservation.StatusChoices.SCHEDULED:
            if now >= end_dt:
                materials_returned += _complete_reservation(r, now)
                completed += 1
            elif now >= start_dt:
                r.status = Reservation.StatusChoices.ONGOING
                r.save(update_fields=['status', 'updated_at'])
                started += 1
        elif r.status == Reservation.StatusChoices.ONGOING:
            if now >= end_dt:
                materials_returned += _complete_reservation(r, now)
                completed += 1

    return {
        'started': started,
        'completed': completed,
        'materials_returned': materials_returned,
    }


def _complete_reservation(reservation, now):
    """
    Marca DONE + auto-return de materiais PENDING + log.

    Retorna a quantidade de materiais retornados (para o resumo da task).
    """
    with transaction.atomic():
        reservation.status = Reservation.StatusChoices.DONE
        reservation.save(update_fields=['status', 'updated_at'])

        pending = (
            ReservationMaterial.objects
            .select_for_update()
            .filter(
                reservation=reservation,
                return_status=ReservationMaterial.ReturnStatus.PENDING,
            )
            .select_related('material')
        )

        count = 0
        for rm in pending:
            material = rm.material
            material.available_quantity += rm.quantity
            material.save(update_fields=['available_quantity', 'updated_at'])

            rm.return_status = ReservationMaterial.ReturnStatus.AUTO
            rm.returned_at = now
            rm.save(update_fields=['return_status', 'returned_at'])

            create_log(
                user=reservation.user,
                action_type=ActivityLog.ActionChoices.RETURN,
                entity_type=ActivityLog.EntityChoices.MATERIAL,
                entity_id=str(material.id),
                description=(
                    f'{reservation.user.name} devolveu {rm.quantity} de '
                    f'{material.name} (conclusão automática)'
                ),
                icon='📦',
            )
            count += 1

        create_log(
            user=reservation.user,
            action_type=ActivityLog.ActionChoices.COMPLETE,
            entity_type=ActivityLog.EntityChoices.RESERVATION,
            entity_id=reservation.id,
            description=(
                f'Reserva em {reservation.venue.name} concluída automaticamente'
            ),
            icon='✅',
        )
        return count


def generate_calendar_token(user):
    """
    Gera um novo token webcal para o usuário.

    - Se já existir token ativo, revoga
    - Retorna o CalendarSubscriptionToken criado (com token em claro)
    """
    CalendarSubscriptionToken.objects.filter(
        user=user, is_active=True,
    ).update(is_active=False, revoked_at=timezone.now())

    token_str = secrets.token_urlsafe(32)  # ~43 chars
    return CalendarSubscriptionToken.objects.create(
        user=user,
        token=token_str,
    )


def revoke_calendar_token(user):
    """
    Revoga o token ativo do usuário (se houver).

    Returns:
        True se havia token ativo e foi revogado, False se não havia.
    """
    updated = CalendarSubscriptionToken.objects.filter(
        user=user, is_active=True,
    ).update(is_active=False, revoked_at=timezone.now())
    return updated > 0


@transaction.atomic
def confirm_early_return(reservation, user):
    """
    Confirma devolução antecipada de materiais.

    - Só permitido se reserva está SCHEDULED ou ONGOING
    - Marca PENDING → CONFIRMED + returned_at=now
    - Devolve available_quantity
    - Logs ActivityLog(RETURN, MATERIAL)

    Ref: RF-RES-17.
    """
    if reservation.status in (
        Reservation.StatusChoices.DONE,
        Reservation.StatusChoices.CANCELED,
    ):
        raise ValidationError(
            'Não é possível confirmar devolução de reserva já finalizada.'
        )

    pending = (
        ReservationMaterial.objects
        .select_for_update()
        .filter(
            reservation=reservation,
            return_status=ReservationMaterial.ReturnStatus.PENDING,
        )
        .select_related('material')
    )

    if not pending.exists():
        raise ValidationError('Não há materiais pendentes para devolver.')

    now = timezone.now()
    for rm in pending:
        material = rm.material
        material.available_quantity += rm.quantity
        material.save(update_fields=['available_quantity', 'updated_at'])

        rm.return_status = ReservationMaterial.ReturnStatus.CONFIRMED
        rm.returned_at = now
        rm.save(update_fields=['return_status', 'returned_at'])

        create_log(
            user=user,
            action_type=ActivityLog.ActionChoices.RETURN,
            entity_type=ActivityLog.EntityChoices.MATERIAL,
            entity_id=str(material.id),
            description=(
                f'{user.name} confirmou devolução antecipada de '
                f'{rm.quantity} de {material.name}'
            ),
            icon='📦',
        )


@transaction.atomic
def report_material_loss(
    reservation, material_id, quantity, return_status, user, notes='',
):
    """
    Reporta perda/avaria de material de uma reserva.

    - return_status deve ser LOST ou DAMAGED
    - Decrementa material.total_quantity (item inutilizado)
    - available_quantity NÃO muda (já estava decrementado)
    - Se quantity < rm.quantity, cria nova linha PENDING com o restante
    - Logs ActivityLog(UPDATE, MATERIAL)

    Ref: RF-RES-18, RN-24, CA-MAT-05.
    """
    if return_status not in (
        ReservationMaterial.ReturnStatus.LOST,
        ReservationMaterial.ReturnStatus.DAMAGED,
    ):
        raise ValidationError(
            'return_status deve ser LOST ou DAMAGED.'
        )

    if reservation.status in (
        Reservation.StatusChoices.DONE,
        Reservation.StatusChoices.CANCELED,
    ):
        raise ValidationError(
            'Não é possível reportar perda em reserva já finalizada.'
        )

    try:
        rm = (
            ReservationMaterial.objects
            .select_for_update()
            .select_related('material')
            .get(
                reservation=reservation,
                material_id=material_id,
                return_status=ReservationMaterial.ReturnStatus.PENDING,
            )
        )
    except ReservationMaterial.DoesNotExist:
        raise ValidationError('Material não está nesta reserva ou já foi processado.')
    except ReservationMaterial.MultipleObjectsReturned:
        raise ValidationError(
            'Existem múltiplos registros pendentes para este material.'
        )

    if rm.return_status != ReservationMaterial.ReturnStatus.PENDING:
        raise ValidationError(
            f'Material já foi processado (status: {rm.return_status}).'
        )

    if quantity < 1:
        raise ValidationError('Quantidade deve ser pelo menos 1.')

    if quantity > rm.quantity:
        raise ValidationError(
            f'Quantidade ({quantity}) excede o total da reserva '
            f'({rm.quantity}).'
        )

    material = rm.material
    now = timezone.now()

    if quantity < rm.quantity:
        # Split: linha original vira LOST/DAMAGED, nova linha PENDING
        remaining = rm.quantity - quantity

        # Cria nova linha PENDING com o restante
        ReservationMaterial.objects.create(
            reservation=reservation,
            material=material,
            quantity=remaining,
            return_status=ReservationMaterial.ReturnStatus.PENDING,
        )

        # Marca original como LOST/DAMAGED com qty reportada
        rm.quantity = quantity
        rm.return_status = return_status
        rm.returned_at = now
        rm.return_notes = notes
        rm.save(update_fields=[
            'quantity', 'return_status', 'returned_at', 'return_notes',
        ])
    else:
        # Total reportado
        rm.return_status = return_status
        rm.returned_at = now
        rm.return_notes = notes
        rm.save(update_fields=['return_status', 'returned_at', 'return_notes'])

    # Ajusta total_quantity (item está inutilizado)
    material.total_quantity -= quantity
    if material.total_quantity < 0:
        material.total_quantity = 0
    material.save(update_fields=['total_quantity', 'updated_at'])

    create_log(
        user=user,
        action_type=ActivityLog.ActionChoices.UPDATE,
        entity_type=ActivityLog.EntityChoices.MATERIAL,
        entity_id=str(material.id),
        description=(
            f'{user.name} reportou {return_status} de {quantity} '
            f'de {material.name}'
        ),
        icon='⚠️',
    )

    return rm, quantity
