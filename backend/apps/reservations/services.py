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
from rest_framework.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from apps.activity_logs.services import create_log
from apps.activity_logs.models import ActivityLog
from datetime import datetime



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