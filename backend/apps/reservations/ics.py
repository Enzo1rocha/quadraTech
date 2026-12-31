"""
Gerador de arquivos iCalendar (.ics) para o QuadraTech.

Fluxo (SRS RF-RES-20, RF-RES-21):
- Nível 1: GET /api/reservations/me/calendar.ics — download
- Nível 2: GET /api/reservations/calendar/{token}.ics — webcal

Usa floating time (sem Z / TZID) porque as reservas no banco são
naive (reservation_date + start_time/end_time). O cliente de
calendário renderiza no fuso do usuário.
"""
from datetime import datetime

from django.utils import timezone

from apps.reservations.models import Reservation


def _escape(text):
    """Escapa caracteres especiais do formato iCalendar."""
    if not text:
        return ''
    return (
        str(text)
        .replace('\\', '\\\\')
        .replace(';', '\\;')
        .replace(',', '\\,')
        .replace('\n', '\\n')
        .replace('\r', '')
    )


def _format_floating(dt):
    """Formato floating (sem TZ): YYYYMMDDTHHMMSS."""
    return dt.strftime('%Y%m%dT%H%M%S')


def _build_description(reservation):
    parts = [f'Local: {reservation.venue.name}']
    if reservation.class_obj:
        parts.append(f'Turma: {reservation.class_obj.acronym_and_year}')
    parts.append(f'Status: {reservation.status}')
    return '\n'.join(parts)


def generate_ics(reservations, *, cal_name='QuadraTech Reservations'):
    """
    Gera o conteúdo .ics (string) para a lista de reservas.

    Reservas CANCELED são excluídas da saída.
    """
    now_utc = timezone.now().strftime('%Y%m%dT%H%M%SZ')

    lines = [
        'BEGIN:VCALENDAR',
        'VERSION:2.0',
        'PRODID:-//QuadraTech//Reservations//EN',
        'CALSCALE:GREGORIAN',
        'METHOD:PUBLISH',
        f'X-WR-CALNAME:{_escape(cal_name)}',
        'X-WR-TIMEZONE:UTC',
    ]

    for r in reservations:
        if r.status == Reservation.StatusChoices.CANCELED:
            continue

        start_dt = datetime.combine(r.reservation_date, r.start_time)
        end_dt = datetime.combine(r.reservation_date, r.end_time)

        summary = r.title or f'Reserva - {r.venue.name}'

        lines.extend([
            'BEGIN:VEVENT',
            f'UID:{r.id}@quadratech',
            f'DTSTAMP:{now_utc}',
            f'DTSTART:{_format_floating(start_dt)}',
            f'DTEND:{_format_floating(end_dt)}',
            f'SUMMARY:{_escape(summary)}',
            f'LOCATION:{_escape(r.venue.name)}',
            f'DESCRIPTION:{_escape(_build_description(r))}',
            'END:VEVENT',
        ])

    lines.append('END:VCALENDAR')
    return '\r\n'.join(lines) + '\r\n'
