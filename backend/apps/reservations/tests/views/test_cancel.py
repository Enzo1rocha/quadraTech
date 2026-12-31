from datetime import time, timedelta

from django.utils import timezone
from rest_framework import status

from apps.reservations.models import Reservation
from apps.reservations.tests.views.test_avulsa_excecao import ReservationsBaseTestCase


class CancelEndpointPermissionTests(ReservationsBaseTestCase):

    def _make_reservation(self, user, days_ahead=5):
        return Reservation.objects.create(
            user=user,
            venue=self.venue,
            reservation_date=timezone.now().date() + timedelta(days=days_ahead),
            start_time=time(14, 0),
            end_time=time(15, 0),
        )

    def test_owner_can_cancel_own(self):
        r = self._make_reservation(self.teacher)
        self._authenticate(self.teacher)
        response = self.client.post(f'/api/reservations/{r.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.StatusChoices.CANCELED)

    def test_teacher_cannot_cancel_other_teachers(self):
        r = self._make_reservation(self.support)
        self._authenticate(self.teacher)
        response = self.client.post(f'/api/reservations/{r.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.StatusChoices.SCHEDULED)

    def test_admin_can_cancel_any(self):
        r = self._make_reservation(self.teacher)
        self._authenticate(self.admin)
        response = self.client.post(f'/api/reservations/{r.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_director_can_cancel_any(self):
        r = self._make_reservation(self.teacher)
        self._authenticate(self.director)
        response = self.client.post(f'/api/reservations/{r.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_support_can_cancel_any(self):
        r = self._make_reservation(self.teacher)
        self._authenticate(self.support)
        response = self.client.post(f'/api/reservations/{r.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_cancel_sets_manual_reason(self):
        r = self._make_reservation(self.teacher)
        self._authenticate(self.teacher)
        self.client.post(f'/api/reservations/{r.id}/cancel/')
        r.refresh_from_db()
        self.assertEqual(r.cancel_reason, 'MANUAL')

    def test_cancel_nonexistent_returns_404(self):
        self._authenticate(self.admin)
        fake_id = '00000000-0000-0000-0000-000000000000'
        response = self.client.post(f'/api/reservations/{fake_id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_cancel_already_canceled_returns_400(self):
        r = self._make_reservation(self.teacher)
        r.status = Reservation.StatusChoices.CANCELED
        r.save()
        self._authenticate(self.teacher)
        response = self.client.post(f'/api/reservations/{r.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cancel_done_returns_400(self):
        r = self._make_reservation(self.teacher)
        r.status = Reservation.StatusChoices.DONE
        r.save()
        self._authenticate(self.admin)
        response = self.client.post(f'/api/reservations/{r.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cancel_past_returns_400(self):
        r = Reservation.objects.create(
            user=self.teacher,
            venue=self.venue,
            reservation_date=timezone.now().date() - timedelta(days=1),
            start_time=time(14, 0),
            end_time=time(15, 0),
        )
        self._authenticate(self.teacher)
        response = self.client.post(f'/api/reservations/{r.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
