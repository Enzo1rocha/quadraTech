from datetime import time, timedelta

from django.utils import timezone
from rest_framework import status
from apps.reservations.models import Reservation, ReservationMaterial
from apps.reservations.tests.views.test_avulsa_excecao import ReservationsBaseTestCase


class ReportLossEndpointTests(ReservationsBaseTestCase):

    def setUp(self):
        super().setUp()
        self.material.available_quantity = 7
        self.material.save()
        self.reservation = Reservation.objects.create(
            user=self.teacher, venue=self.venue,
            reservation_date=timezone.now().date() + timedelta(days=5),
            start_time=time(14, 0), end_time=time(15, 0),
        )
        ReservationMaterial.objects.create(
            reservation=self.reservation, material=self.material, quantity=3,
        )

    def _payload(self, **overrides):
        data = {
            'material_id': str(self.material.id),
            'quantity': 1,
            'return_status': 'LOST',
            'notes': 'Caiu e furou',
        }
        data.update(overrides)
        return data

    def test_owner_reports_loss(self):
        self._authenticate(self.teacher)
        response = self.client.post(
            f'/api/reservations/{self.reservation.id}/report-loss/',
            self._payload(),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.material.refresh_from_db()
        self.assertEqual(self.material.total_quantity, 9)

    def test_admin_reports_any(self):
        self._authenticate(self.admin)
        response = self.client.post(
            f'/api/reservations/{self.reservation.id}/report-loss/',
            self._payload(),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_teacher_cannot_report_other(self):
        other = Reservation.objects.create(
            user=self.support, venue=self.venue,
            reservation_date=timezone.now().date() + timedelta(days=5),
            start_time=time(16, 0), end_time=time(17, 0),
        )
        self._authenticate(self.teacher)
        response = self.client.post(
            f'/api/reservations/{other.id}/report-loss/',
            self._payload(),
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_invalid_status_returns_400(self):
        self._authenticate(self.teacher)
        response = self.client.post(
            f'/api/reservations/{self.reservation.id}/report-loss/',
            self._payload(return_status='AUTO'),
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_quantity_exceeds_returns_400(self):
        self._authenticate(self.teacher)
        response = self.client.post(
            f'/api/reservations/{self.reservation.id}/report-loss/',
            self._payload(quantity=10),
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_nonexistent_reservation_returns_404(self):
        self._authenticate(self.teacher)
        response = self.client.post(
            '/api/reservations/00000000-0000-0000-0000-000000000000/report-loss/',
            self._payload(),
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_requires_authentication(self):
        response = self.client.post(
            f'/api/reservations/{self.reservation.id}/report-loss/',
            self._payload(),
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
