from rest_framework.exceptions import ValidationError
from .models import Reservation
from datetime import datetime
from services.holiday_service import get_holidays


def get_holiday_name(reservation_date):
    """
    Retorna o nome do feriado se a data for feriado nacional,
    ou None se não for. Usa BrasilAPI (via services.holiday_service).

    Ref: RN-34.
    """
    holidays = get_holidays(reservation_date.year)
    reservation_str = reservation_date.strftime('%Y-%m-%d')
    for holiday in holidays:
        if holiday['date'] == reservation_str:
            return holiday['name']
    return None


def check_user_conflict(user, date, start_time, end_time):

    queryset = Reservation.objects.filter(
        user=user,
        reservation_date=date
    )

    return check_time_overlap(
        queryset,
        start_time,
        end_time
    )


def check_class_conflict(class_obj, date, start_time, end_time):

    queryset = Reservation.objects.filter(
        class_obj=class_obj,
        reservation_date=date
    )

    return check_time_overlap(
        queryset,
        start_time,
        end_time
    )


def check_venue_conflict(venue, date, start_time, end_time):

    queryset = Reservation.objects.filter(
        venue=venue,
        reservation_date=date
    )

    return check_time_overlap(
        queryset,
        start_time,
        end_time
    )


def check_time_overlap(queryset, start_time, end_time):

    return queryset.filter(
        start_time__lt=end_time,
        end_time__gt=start_time
    ).exists()


def validate_class_grade_compliance(
    class_obj,
    reservation_date,
    start_time,
    end_time,
    is_extra=False,
):
    """
    Valida conformidade da reserva com a grade da turma.

    Regra SRS (RN-32):
    - class_obj = None → avulsa, nada a validar
    - is_extra = True  → permite fora da grade (justificativa exigida em outro lugar)
    - caso contrário: reserva DEVE bater com dia + horário da turma

    Raises:
        ValidationError se a reserva não está em conformidade.
    """
    if class_obj is None:
        return

    if is_extra:
        return

    weekday_map = {
        0: 'MON', 1: 'TUE', 2: 'WED', 3: 'THU',
        4: 'FRI', 5: 'SAT', 6: 'SUN',
    }
    weekday = weekday_map[reservation_date.weekday()]

    if weekday not in class_obj.class_days:
        raise ValidationError(
            'Reserva fora da grade da turma (dia). '
            'Use is_extra=True para exceções.'
        )

    if start_time != class_obj.start_time or end_time != class_obj.end_time:
        raise ValidationError(
            'Horário não corresponde à grade da turma. '
            'Use is_extra=True para exceções.'
        )


def validate_not_sunday(reservation_date):

    if reservation_date.weekday() == 6:
        raise ValidationError(
            'Não é permitido agendar aos domingos.'
        )


def validate_venue_status(venue):
    if venue.venue_status.name != 'OPERATIONAL':
        raise ValidationError(
            'Esta quadra não está disponível para reservas.'
        )


def is_valid_date_range(start_str, end_str):
    try:
        start = datetime.strptime(start_str, '%Y-%m-%d')
        end = datetime.strptime(end_str, '%Y-%m-%d')

        return start < end
    except ValueError:
        return False
