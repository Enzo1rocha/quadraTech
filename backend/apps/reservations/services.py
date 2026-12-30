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
    Cria reserva com todas as validações de negócio.

    Args:
        data: dict com os campos validados pelo serializer
        user: User que está criando (para checar permissão de override).
              Se None, usa data['user'].

    Levanta ValidationError estruturado quando:
    - local não está OPERATIONAL
    - domingo
    - conflito de local/usuário/turma
    - grade da turma não bate (a menos que is_extra)
    - feriado sem override (a menos que holiday_override=True e role permitido)
    - estoque insuficiente de material

    Refs: RF-RES-01..08, RN-03..07, RN-32, RN-34.
    """
    from rest_framework.exceptions import APIException
    from apps.users.models import User

    data = data.copy()  # não mutar o input
    materials_data = data.pop('materials', [])
    acting_user = user or data.get('user')
    if acting_user is None:
        raise ValidationError('Usuário é obrigatório.')

    # --- Local operacional ---
    validate_venue_status(data['venue'])

    # --- Domingo ---
    if data['reservation_date'].weekday() == 6:
        raise ValidationError('Não é permitido agendar aos domingos.')

    # --- Feriado ---
    holiday_name = get_holiday_name(data['reservation_date'])
    if holiday_name:
        holiday_override = data.get('holiday_override', False)
        can_override = acting_user.role in ('ADMIN', 'DIRECTOR', 'SUPPORT')

        if not holiday_override:
            # 409 com info para o cliente decidir
            from rest_framework import status as drf_status
            from rest_framework.exceptions import APIException

            class HolidayConflict(APIException):
                status_code = drf_status.HTTP_409_CONFLICT

            exc = HolidayConflict(
                detail=(
                    f'Data é feriado nacional ({holiday_name}). '
                    'Confirme com override_holiday=true para prosseguir.'
                    if can_override
                    else f'Data é feriado nacional ({holiday_name}). '
                         'Peça a um administrador para criar a reserva.'
                ),
            )
            # Adiciona can_override na resposta
            exc.detail = {
                'detail': str(exc.detail) if isinstance(exc.detail, str) else exc.detail,
                'code': 'HOLIDAY_CONFLICT',
                'can_override': can_override,
            }
            raise exc

        if not can_override:
            raise ValidationError(
                f'Você não tem permissão para reservar em feriado ({holiday_name}).'
            )
        # Se chegou aqui: override válido, marca no data
        data['holiday_override'] = True

    # --- Conflitos ---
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

    # --- Grade da turma ---
    validate_class_grade_compliance(
        data.get('class_obj'),
        data['reservation_date'],
        data['start_time'],
        data['end_time'],
        is_extra=data.get('is_extra', False),
    )

    # --- Cria reserva ---
    reservation = Reservation.objects.create(**data)

    # --- Materiais ---
    for item in materials_data:
        material = Material.objects.get(id=item['material_id'])
        quantity = item['quantity']

        if material.available_quantity < quantity:
            raise ValidationError(
                f'Estoque insuficiente para {material.name} '
                f'(disponível: {material.available_quantity}, pedido: {quantity}).'
            )

        ReservationMaterial.objects.create(
            reservation=reservation,
            material=material,
            quantity=quantity,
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

    # --- Log da reserva ---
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
def cancel_reservation(reservation, user):

    now = timezone.now()

    end_datetime = timezone.make_aware(
        datetime.combine(reservation.reservation_date, reservation.end_time)
    )

    if now > end_datetime:
        raise ValidationError(
            'Não é possível cancelar uma reserva já finalizada.'
        )

    if reservation.status == 'CANCELED':
        raise ValidationError(
            'Essa reserva já foi cancelada.'
        )

    reservation_materials = ReservationMaterial.objects.filter(
        reservation=reservation
    )

    for rm in reservation_materials:
        material = rm.material
        material.available_quantity += rm.quantity

        create_log(
            user=user,
            action_type=ActivityLog.ActionChoices.RETURN,
            entity_type=ActivityLog.EntityChoices.MATERIAL,
            entity_id=str(material.id),
            description=f"{user.name} cancelou a reserva de {rm.quantity} de {material.name}",
            icon='📦'
        )

        material.save()

    reservation.status = 'CANCELED'
    reservation.save()

    create_log(
        user=user,
        action_type=ActivityLog.ActionChoices.CANCEL,
        entity_type=ActivityLog.EntityChoices.RESERVATION,
        entity_id=reservation.id,
        description=f'{user.name} cancelou uma reserva em {reservation.venue.name}',
        icon='❌'
    )

    return reservation
