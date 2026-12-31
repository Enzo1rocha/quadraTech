from datetime import time, timedelta


from django.utils import timezone
from rest_framework import status

from apps.reservations.models import Reservation
from apps.reservations.tests.views.test_avulsa_excecao import ReservationsBaseTestCase


class CalendarFilterTests(ReservationsBaseTestCase):

    def setUp(self):
        super().setUp()
        self.today = timezone.now().date()
        # Cria 3 reservas em dias diferentes
        self.r1 = Reservation.objects.create(
            user=self.teacher, venue=self.venue,
            reservation_date=self.today + timedelta(days=1),
            start_time=time(14, 0), end_time=time(15, 0),
        )
        self.r2 = Reservation.objects.create(
            user=self.teacher,
            venue=self.venue,
            reservation_date=self.today + timedelta(days=3),
            start_time=time(14, 0),
            end_time=time(15, 0),
        )
        # Reserva de outro usuário
        self.r3 = Reservation.objects.create(
            user=self.support, venue=self.venue,
            reservation_date=self.today + timedelta(days=1),
            start_time=time(16, 0), end_time=time(17, 0),
        )

    def _query(self, **params):
        query = '&'.join(f'{k}={v}' for k, v in params.items())
        return f'/api/reservations/calendar/?{query}'

    def test_returns_all_in_range(self):
        self._authenticate(self.admin)
        response = self.client.get(self._query(
            start_date=self.today.isoformat(),
            end_date=(self.today + timedelta(days=5)).isoformat(),
        ))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Todos os 3 dias no dict
        self.assertEqual(len(response.data), 2)

    def test_filter_by_venue(self):
        self._authenticate(self.admin)
        response = self.client.get(self._query(
            start_date=self.today.isoformat(),
            end_date=(self.today + timedelta(days=5)).isoformat(),
            venue_id=str(self.venue.id),
        ))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filter_by_user(self):
        self._authenticate(self.admin)
        response = self.client.get(self._query(
            start_date=self.today.isoformat(),
            end_date=(self.today + timedelta(days=5)).isoformat(),
            user_id=str(self.teacher.id),
        ))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Só reservas do teacher
        total_events = sum(
            len(events)
            for day in response.data.values()
            for events in day.values()
        )
        self.assertEqual(total_events, 2)

    def test_invalid_date_range_returns_400(self):
        self._authenticate(self.admin)
        response = self.client.get(self._query(
            start_date=(self.today + timedelta(days=5)).isoformat(),
            end_date=self.today.isoformat(),
        ))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_dates_returns_400(self):
        self._authenticate(self.admin)
        response = self.client.get('/api/reservations/calendar/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_date_format_returns_400(self):
        self._authenticate(self.admin)
        response = self.client.get(self._query(
            start_date='not-a-date',
            end_date='also-not',
        ))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_grouped_by_date_and_time(self):
        self._authenticate(self.admin)
        response = self.client.get(self._query(
            start_date=self.today.isoformat(),
            end_date=(self.today + timedelta(days=5)).isoformat(),
        ))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Cada chave de data tem chaves de hora
        for day_key, hours in response.data.items():
            self.assertIsInstance(hours, dict)
            for hour_key, events in hours.items():
                self.assertIsInstance(events, list)
