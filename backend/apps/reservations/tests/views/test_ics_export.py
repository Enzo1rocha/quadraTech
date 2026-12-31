from datetime import time, timedelta
from django.utils import timezone
from rest_framework import status
from apps.reservations.models import Reservation
from apps.reservations.tests.views.test_avulsa_excecao import ReservationsBaseTestCase


class IcsExportTests(ReservationsBaseTestCase):

    def _make(self, days_ahead=5, **overrides):
        defaults = {
            'user': self.teacher, 'venue': self.venue,
            'reservation_date': timezone.now().date() + timedelta(days=days_ahead),
            'start_time': time(14, 0), 'end_time': time(15, 0),
        }
        defaults.update(overrides)
        return Reservation.objects.create(**defaults)

    def test_returns_calendar_content_type(self):
        self._make()
        self._authenticate(self.teacher)
        response = self.client.get('/api/reservations/me/calendar.ics')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('text/calendar', response['Content-Type'])

    def test_returns_attachment_disposition(self):
        self._make()
        self._authenticate(self.teacher)
        response = self.client.get('/api/reservations/me/calendar.ics')
        self.assertIn('attachment', response['Content-Disposition'])
        self.assertIn('.ics', response['Content-Disposition'])

    def test_ics_structure_valid(self):
        self._make()
        self._authenticate(self.teacher)
        response = self.client.get('/api/reservations/me/calendar.ics')
        content = response.content.decode('utf-8')
        self.assertTrue(content.startswith('BEGIN:VCALENDAR'))
        self.assertTrue(content.rstrip().endswith('END:VCALENDAR'))
        self.assertIn('VERSION:2.0', content)
        self.assertIn('PRODID:-//QuadraTech//Reservations//EN', content)

    def test_contains_own_reservations_only(self):
        self._make()
        Reservation.objects.create(
            user=self.support, venue=self.venue,
            reservation_date=timezone.now().date() + timedelta(days=5),
            start_time=time(16, 0), end_time=time(17, 0),
        )
        self._authenticate(self.teacher)
        response = self.client.get('/api/reservations/me/calendar.ics')
        content = response.content.decode()
        # 1 VEVENT (próprio), não 2
        self.assertEqual(content.count('BEGIN:VEVENT'), 1)

    def test_excludes_canceled(self):
        self._make(status=Reservation.StatusChoices.CANCELED)
        self._make(days_ahead=10)
        self._authenticate(self.teacher)
        response = self.client.get('/api/reservations/me/calendar.ics')
        content = response.content.decode()
        self.assertEqual(content.count('BEGIN:VEVENT'), 1)

    def test_contains_vevent_details(self):
        self._make(title='Treino Futsal')
        self._authenticate(self.teacher)
        response = self.client.get('/api/reservations/me/calendar.ics')
        content = response.content.decode()
        self.assertIn('SUMMARY:Treino Futsal', content)
        self.assertIn(f'LOCATION:{self.venue.name}', content)
        self.assertIn('UID:', content)
        self.assertIn('DTSTART:', content)
        self.assertIn('DTEND:', content)

    def test_requires_authentication(self):
        response = self.client.get('/api/reservations/me/calendar.ics')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_escapes_special_chars(self):
        self._make(title='Treino; com, especiais\\aqui')
        self._authenticate(self.teacher)
        response = self.client.get('/api/reservations/me/calendar.ics')
        content = response.content.decode()
        # Deve estar escapado
        self.assertIn('Treino\\; com\\, especiais\\\\aqui', content)

    def test_empty_calendar_when_no_reservations(self):
        self._authenticate(self.teacher)
        response = self.client.get('/api/reservations/me/calendar.ics')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        content = response.content.decode()
        self.assertIn('BEGIN:VCALENDAR', content)
        self.assertIn('END:VCALENDAR', content)
        self.assertEqual(content.count('BEGIN:VEVENT'), 0)
