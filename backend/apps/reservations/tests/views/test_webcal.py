from datetime import time, timedelta
from django.utils import timezone
from rest_framework import status
from apps.reservations.models import CalendarSubscriptionToken, Reservation
from apps.reservations.tests.views.test_avulsa_excecao import ReservationsBaseTestCase
class CalendarTokenManageTests(ReservationsBaseTestCase):

    def test_get_when_no_token_returns_404(self):
        self._authenticate(self.teacher)
        response = self.client.get('/api/reservations/me/calendar-token/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_post_creates_token(self):
        self._authenticate(self.teacher)
        response = self.client.post('/api/reservations/me/calendar-token/')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', response.data)
        self.assertIn('webcal_url', response.data)
        self.assertIn('https_url', response.data)
        self.assertTrue(
            CalendarSubscriptionToken.objects.filter(
                user=self.teacher, is_active=True,
            ).exists()
        )

    def test_post_revokes_previous(self):
        self._authenticate(self.teacher)
        r1 = self.client.post('/api/reservations/me/calendar-token/')
        r2 = self.client.post('/api/reservations/me/calendar-token/')
        self.assertNotEqual(r1.data['token'], r2.data['token'])
        active_count = CalendarSubscriptionToken.objects.filter(
            user=self.teacher, is_active=True,
        ).count()
        self.assertEqual(active_count, 1)

    def test_get_after_post_returns_active(self):
        self._authenticate(self.teacher)
        self.client.post('/api/reservations/me/calendar-token/')
        response = self.client.get('/api/reservations/me/calendar-token/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['is_active'])
        # GET não expõe o token em si
        self.assertNotIn('token', response.data)

    def test_delete_revokes(self):
        self._authenticate(self.teacher)
        self.client.post('/api/reservations/me/calendar-token/')
        response = self.client.delete('/api/reservations/me/calendar-token/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            CalendarSubscriptionToken.objects.filter(
                user=self.teacher, is_active=True,
            ).exists()
        )

    def test_delete_with_no_active_returns_404(self):
        self._authenticate(self.teacher)
        response = self.client.delete('/api/reservations/me/calendar-token/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_requires_authentication(self):
        response = self.client.post('/api/reservations/me/calendar-token/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PublicCalendarIcsTests(ReservationsBaseTestCase):

    def setUp(self):
        super().setUp()
        self.token = CalendarSubscriptionToken.objects.create(
            user=self.teacher, token='test-token-' + 'a' * 50,
        )
        Reservation.objects.create(
            user=self.teacher, venue=self.venue,
            reservation_date=timezone.now().date() + timedelta(days=5),
            start_time=time(14, 0), end_time=time(15, 0),
        )

    def test_valid_token_returns_ics(self):
        response = self.client.get(
            f'/api/reservations/calendar/{self.token.token}.ics'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('text/calendar', response['Content-Type'])
        content = response.content.decode()
        self.assertIn('BEGIN:VCALENDAR', content)
        self.assertEqual(content.count('BEGIN:VEVENT'), 1)

    def test_invalid_token_returns_404(self):
        response = self.client.get(
            '/api/reservations/calendar/invalid-token.ics'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_revoked_token_returns_404(self):
        self.token.revoke()
        response = self.client.get(
            f'/api/reservations/calendar/{self.token.token}.ics'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_public_no_auth_required(self):
        """Sem cookies, ainda funciona (token é a autenticação)."""
        response = self.client.get(
            f'/api/reservations/calendar/{self.token.token}.ics'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_updates_last_accessed_at(self):
        self.assertIsNone(self.token.last_accessed_at)
        self.client.get(f'/api/reservations/calendar/{self.token.token}.ics')
        self.token.refresh_from_db()
        self.assertIsNotNone(self.token.last_accessed_at)

    def test_only_returns_token_owner_reservations(self):
        # Reserva de outro usuário
        Reservation.objects.create(
            user=self.support, venue=self.venue,
            reservation_date=timezone.now().date() + timedelta(days=5),
            start_time=time(16, 0), end_time=time(17, 0),
        )
        response = self.client.get(
            f'/api/reservations/calendar/{self.token.token}.ics'
        )
        content = response.content.decode()
        # Só a reserva do teacher
        self.assertEqual(content.count('BEGIN:VEVENT'), 1)
