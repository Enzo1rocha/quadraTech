"""
Serviços de domínio do app venues.

Ref: RF-VEN-05, RN-23, CA-VEN-03, CA-VEN-04.
"""
import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.activity_logs.models import ActivityLog
from apps.activity_logs.services import create_log
from apps.notices.models import Notice, NoticeDuration, NoticeType
from apps.reservations.models import Reservation
from apps.reservations.services import cancel_reservation

from .models import VenueStatus

logger = logging.getLogger(__name__)


MAINTENANCE_NOTICE_TYPE = 'Manutenção'
MAINTENANCE_NOTICE_DURATION_NAME = '1 dia'
MAINTENANCE_NOTICE_DURATION_HOURS = 24

CASCADE_TARGET_STATUSES = (
    VenueStatus.MAINTENANCE,
    VenueStatus.BLOCKED,
)


@transaction.atomic
def handle_venue_status_change(venue, old_status_name, new_status_name, user):
    """
    Cascata ao mudar status de um local para MAINTENANCE/BLOCKED.

    Fluxo (RF-VEN-05, RN-23, CA-VEN-03):
    1. Cancela todas as reservas futuras SCHEDULED do local
       (via cancel_reservation com reason='VENUE_STATUS_CHANGED')
    2. Devolve materiais (cancel_reservation faz isso)
    3. Cria um Notice de manutenção vinculado ao local
    4. Registra ActivityLog com resumo

    Reservas ONGOING não são canceladas (CA-VEN-04) — o alerta
    é registrado no metadata do ActivityLog do venue.

    Returns:
        dict com {cancelled_count, ongoing_count, notice_id}
    """
    if new_status_name not in CASCADE_TARGET_STATUSES:
        return {
            'cancelled_count': 0,
            'ongoing_count': 0,
            'notice_id': None,
        }

    today = timezone.now().date()

    future_scheduled = (
        Reservation.objects
        .filter(
            venue=venue,
            reservation_date__gte=today,
            status=Reservation.StatusChoices.SCHEDULED,
        )
        .select_related('user', 'venue')
        .order_by('reservation_date', 'start_time')
    )

    ongoing = (
        Reservation.objects
        .filter(
            venue=venue,
            reservation_date=today,
            status=Reservation.StatusChoices.ONGOING,
        )
        .count()
    )

    cancelled_ids = []

    for reservation in future_scheduled:
        try:
            cancel_reservation(
                reservation, user, reason='VENUE_STATUS_CHANGED',
            )
            cancelled_ids.append(str(reservation.id))
        except Exception:
            logger.exception(
                'Falha ao cancelar reserva %s durante cascade do venue %s',
                reservation.id, venue.id,
            )

    notice = _create_maintenance_notice(
        venue=venue,
        new_status_name=new_status_name,
        user=user,
        cancelled_count=len(cancelled_ids),
    )

    notified = _notify_affected_teachers(
        venue=venue,
        new_status_name=new_status_name,
        cancelled_ids=cancelled_ids,
    )

    create_log(
        user=user,
        action_type=ActivityLog.ActionChoices.UPDATE,
        entity_type=ActivityLog.EntityChoices.VENUE,
        entity_id=venue.id,
        description=(
            f'{user.name} alterou status de {venue.name}: '
            f'{old_status_name} → {new_status_name}. '
            f'{len(cancelled_ids)} reserva(s) cancelada(s).'
            + (f' {ongoing} reserva(s) em andamento não cancelada(s).'
               if ongoing else '')
        ),
        icon='🔧',
        metadata={
            'old_status': old_status_name,
            'new_status': new_status_name,
            'cancelled_reservations': cancelled_ids,
            'ongoing_reservations': ongoing,
            'notified_teachers': notified,
        },
    )

    return {
        'cancelled_count': len(cancelled_ids),
        'ongoing_count': ongoing,
        'notice_id': str(notice.id) if notice else None,
        'notified_teachers': notified,
    }


def _notify_affected_teachers(venue, new_status_name, cancelled_ids):
    """
    Envia e-mail de manutenção para cada professor com reserva
    cancelada.

    Um e-mail por professor (não por reserva). Usa template
    'maintenance' com contexto {name, venue_name, message}.

    Ref: RF-VEN-06, RF-NTF-04.
    """
    from apps.notifications.services import notify

    if not cancelled_ids:
        return 0

    cancelled_qs = (
        Reservation.objects
        .filter(id__in=cancelled_ids)
        .select_related('user')
    )

    # Agrupa por usuário
    by_user = {}
    for r in cancelled_qs:
        by_user.setdefault(r.user_id, []).append(r)

    status_label = (
        'manutenção' if new_status_name == VenueStatus.MAINTENANCE
        else 'bloqueado'
    )

    notified = 0
    for user_id, reservations in by_user.items():
        teacher = reservations[0].user
        count = len(reservations)

        try:
            notify(
                channel='EMAIL',
                recipient=teacher.email,
                template='maintenance',
                context={
                    'name': teacher.name,
                    'venue_name': venue.name,
                    'message': (
                        f'O local foi colocado em {status_label}. '
                        f'Você tinha {count} reserva(s) futura(s) '
                        'neste local que foram canceladas.'
                    ),
                },
            )
            notified += 1
        except Exception:
            logger.exception(
                'Falha ao notificar %s sobre manutenção de %s',
                teacher.email, venue.name,
            )

    return notified


def _create_maintenance_notice(venue, new_status_name, user, cancelled_count):
    """
    Cria um aviso de manutenção vinculado ao local.

    Auto-cria NoticeType/NoticeDuration se não existirem, com
    defaults sensatos. Admin pode pré-configurar para customizar.
    """
    notice_type, _ = NoticeType.objects.get_or_create(
        name=MAINTENANCE_NOTICE_TYPE,
    )
    notice_duration, _ = NoticeDuration.objects.get_or_create(
        name=MAINTENANCE_NOTICE_DURATION_NAME,
        defaults={'duration_hours': MAINTENANCE_NOTICE_DURATION_HOURS},
    )

    status_label = (
        'manutenção' if new_status_name == VenueStatus.MAINTENANCE
        else 'bloqueado'
    )

    expires_at = timezone.now() + timedelta(
        hours=notice_duration.duration_hours,
    )

    extra = ''
    if cancelled_count:
        extra = (
            f' {cancelled_count} reserva(s) futura(s) foram '
            'automaticamente canceladas.'
        )

    return Notice.objects.create(
        title=f'Local em {status_label}: {venue.name}',
        description=(
            f'O local {venue.name} foi colocado em {status_label} e '
            f'não está disponível para reservas no momento.{extra}'
        ),
        author=user,
        type=notice_type,
        duration=notice_duration,
        venue=venue,
        is_active=True,
        expires_at=expires_at,
    )
