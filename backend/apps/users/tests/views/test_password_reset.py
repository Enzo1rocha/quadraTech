import re

from django.core import mail
from django.test import TestCase
from django.utils import timezone
from rest_framework import status

from apps.activity_logs.models import ActivityLog
from apps.notifications.models import NotificationLog
from apps.users.models import PasswordResetToken, User
from apps.users.tests.base import AuthBaseTestCase


STRONG_PASSWORD = 'My$tr0ngP@ssw0rd!'


def _extract_plain_token_from_email():
    html = mail.outbox[0].alternatives[0][0]
    return re.search(r'token=([A-Za-z0-9_-]+)', html).group(1)


class PasswordResetRequestEndpointTests(AuthBaseTestCase):

    def setUp(self):
        super().setUp()
        mail.outbox = []

    def test_existing_email_returns_200_and_sends_email(self):
        response = self.client.post(
            '/api/auth/password-reset/',
            {'email': self.teacher.email},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)

    def test_nonexistent_email_returns_200_no_email(self):
        """Anti-enumeração: mesma resposta, sem revelar existência."""
        response = self.client.post(
            '/api/auth/password-reset/',
            {'email': 'naoexiste@test.com'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

    def test_same_response_body_for_existing_and_nonexistent(self):
        r1 = self.client.post(
            '/api/auth/password-reset/',
            {'email': self.teacher.email},
        )
        r2 = self.client.post(
            '/api/auth/password-reset/',
            {'email': 'naoexiste@test.com'},
        )
        self.assertEqual(r1.data, r2.data)

    def test_invalid_email_format_returns_400(self):
        response = self.client.post(
            '/api/auth/password-reset/',
            {'email': 'not-an-email'},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inactive_user_does_not_receive_email(self):
        self.teacher.is_active = False
        self.teacher.save()
        response = self.client.post(
            '/api/auth/password-reset/',
            {'email': self.teacher.email},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

    def test_creates_token_in_db(self):
        self.client.post(
            '/api/auth/password-reset/',
            {'email': self.teacher.email},
        )
        self.assertEqual(
            PasswordResetToken.objects.filter(user=self.teacher).count(), 1,
        )

    def test_invalidates_previous_tokens(self):
        self.client.post(
            '/api/auth/password-reset/',
            {'email': self.teacher.email},
        )
        self.client.post(
            '/api/auth/password-reset/',
            {'email': self.teacher.email},
        )
        tokens = PasswordResetToken.objects.filter(
            user=self.teacher
        ).order_by('created_at')
        self.assertEqual(tokens.count(), 2)
        self.assertIsNotNone(tokens[0].used_at)
        self.assertIsNone(tokens[1].used_at)

    def test_creates_notification_log(self):
        self.client.post(
            '/api/auth/password-reset/',
            {'email': self.teacher.email},
        )
        self.assertTrue(
            NotificationLog.objects.filter(
                recipient=self.teacher.email,
                template='password_reset',
                status='SENT',
            ).exists()
        )

    def test_case_insensitive_email(self):
        response = self.client.post(
            '/api/auth/password-reset/',
            {'email': self.teacher.email.upper()},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)

    def test_endpoint_is_public(self):
        """Não precisa estar autenticado."""
        # Sem chamar _authenticate — cliente é anônimo
        response = self.client.post(
            '/api/auth/password-reset/',
            {'email': 'qualquer@email.com'},
        )
        self.assertNotEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PasswordResetConfirmEndpointTests(AuthBaseTestCase):

    def setUp(self):
        super().setUp()
        mail.outbox = []
        # Cria token via endpoint (fluxo real)
        self.client.post(
            '/api/auth/password-reset/',
            {'email': self.teacher.email},
        )
        self.token_plain = _extract_plain_token_from_email()

    def test_valid_token_resets_password(self):
        response = self.client.post(
            '/api/auth/password-reset/confirm/',
            {
                'token': self.token_plain,
                'new_password': STRONG_PASSWORD,
            },
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.teacher.refresh_from_db()
        self.assertTrue(self.teacher.check_password(STRONG_PASSWORD))

    def test_token_cannot_be_reused(self):
        self.client.post(
            '/api/auth/password-reset/confirm/',
            {'token': self.token_plain, 'new_password': STRONG_PASSWORD},
        )
        response = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'token': self.token_plain, 'new_password': 'An0th3r$tr0ng!'},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_token_returns_400(self):
        response = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'token': 'invalido-xyz', 'new_password': STRONG_PASSWORD},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_expired_token_returns_400(self):
        from datetime import timedelta
        token = PasswordResetToken.objects.get(user=self.teacher)
        token.expires_at = timezone.now() - timedelta(hours=1)
        token.save()

        response = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'token': self.token_plain, 'new_password': STRONG_PASSWORD},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_weak_password_returns_400(self):
        response = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'token': self.token_plain, 'new_password': '123'},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_similar_to_email_returns_400(self):
        response = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'token': self.token_plain, 'new_password': self.teacher.email},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_fields_return_400(self):
        response = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'token': self.token_plain},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_logs_activity_on_success(self):
        self.client.post(
            '/api/auth/password-reset/confirm/',
            {'token': self.token_plain, 'new_password': STRONG_PASSWORD},
        )
        self.assertTrue(
            ActivityLog.objects.filter(
                user=self.teacher,
                action_type=ActivityLog.ActionChoices.UPDATE,
                entity_type=ActivityLog.EntityChoices.USER,
                entity_id=self.teacher.id,
            ).exists()
        )

    def test_does_not_log_on_failure(self):
        ActivityLog.objects.all().delete()
        self.client.post(
            '/api/auth/password-reset/confirm/',
            {'token': 'invalido', 'new_password': STRONG_PASSWORD},
        )
        self.assertFalse(
            ActivityLog.objects.filter(
                user=self.teacher,
                action_type=ActivityLog.ActionChoices.UPDATE,
            ).exists()
        )

    def test_endpoint_is_public(self):
        """Não precisa estar autenticado."""
        response = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'token': 'qualquer', 'new_password': STRONG_PASSWORD},
        )
        # Retorna 400 (token inválido), mas NÃO 401
        self.assertNotEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PasswordResetEndToEndTests(TestCase):
    """Testa o fluxo completo: request → email → confirm → login."""

    def setUp(self):
        mail.outbox = []
        self.user = User.objects.create_user(
            email='e2e@test.com',
            password='oldpassword123456',
            name='E2E User',
            role='TEACHER',
            position='Teacher',
            telephone='99999999999',
        )

    def test_full_flow_old_password_stops_working(self):
        # 1. Request reset
        r1 = self.client.post(
            '/api/auth/password-reset/',
            {'email': self.user.email},
        )
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)

        # 2. Extract token
        token = _extract_plain_token_from_email()

        # 3. Confirm reset
        r2 = self.client.post(
            '/api/auth/password-reset/confirm/',
            {'token': token, 'new_password': STRONG_PASSWORD},
        )
        self.assertEqual(r2.status_code, 200)

        # 4. Old password no longer works
        login_old = self.client.post(
            '/api/auth/login/',
            {'email': self.user.email, 'password': 'oldpassword123456'},
        )
        self.assertEqual(login_old.status_code, 400)

        # 5. New password works
        login_new = self.client.post(
            '/api/auth/login/',
            {'email': self.user.email, 'password': STRONG_PASSWORD},
        )
        self.assertEqual(login_new.status_code, 200)
