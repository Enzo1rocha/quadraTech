import uuid
from datetime import time, timedelta

from django.utils import timezone
from rest_framework import status

from apps.reservations.models import Reservation
from apps.reservations.tests.views.test_avulsa_excecao import ReservationsBaseTestCase


class CancelSeriesEndpointTests(ReservationsBaseTestCase):

    def setUp(self):
        super().setUp()
        self.group = uuid.uuid4()
        self.base_date = timezone.now().date()

    def _make(self, days_ahead, user=None):
        return Reservation.objects.create(
            user=user or self.teacher,
            venue=self.venue,
            reservation_date=self.base_date + timedelta(days=days_ahead),
            start_time=time(14, 0),
            end_time=time(15, 0),
            recurrence_group=self.group,
            is_recurring=True,
        )

    def _payload(self, **overrides):
        data = {
            'recurrence_group': str(self.group),
            'from_date': self.base_date.isoformat(),
        }
        data.update(overrides)
        return data

    def test_owner_cancels_own_series(self):
        self._make(5)
        self._make(10)
        self._authenticate(self.teacher)
        response = self.client.post('/api/reservations/cancel-series/', self._payload())
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['cancelled_count'], 2)

    def test_teacher_cannot_cancel_other_series(self):
        self._make(5, user=self.support)
        self._authenticate(self.teacher)
        response = self.client.post('/api/reservations/cancel-series/', self._payload())
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_cancels_any_series(self):
        self._make(5, user=self.teacher)
        self._authenticate(self.admin)
        response = self.client.post('/api/reservations/cancel-series/', self._payload())
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_director_cancels_any_series(self):
        self._make(5, user=self.teacher)
        self._authenticate(self.director)
        response = self.client.post('/api/reservations/cancel-series/', self._payload())
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_support_cannot_cancel_series(self):
        self._make(5, user=self.teacher)
        self._authenticate(self.support)
        response = self.client.post('/api/reservations/cancel-series/', self._payload())
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_nonexistent_group_returns_404(self):
        self._authenticate(self.admin)
        response = self.client.post('/api/reservations/cancel-series/', {
            'recurrence_group': str(uuid.uuid4()),
            'from_date': self.base_date.isoformat(),
        })
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_unauthenticated_returns_401(self):
        response = self.client.post('/api/reservations/cancel-series/', self._payload())
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_invalid_uuid_returns_400(self):
        self._authenticate(self.admin)
        response = self.client.post('/api/reservations/cancel-series/', {
            'recurrence_group': 'not-a-uuid',
            'from_date': self.base_date.isoformat(),
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_from_date_filters_correctly(self):
        self._make(5)
        self._make(10)
        self._make(15)
        self._authenticate(self.teacher)
        response = self.client.post('/api/reservations/cancel-series/', {
            'recurrence_group': str(self.group),
            'from_date': (self.base_date + timedelta(days=8)).isoformat(),
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['cancelled_count'], 2)
