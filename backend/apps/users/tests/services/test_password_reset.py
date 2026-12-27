import hashlib
from datetime import timedelta

from django.core import mail
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.notifications.models import NotificationLog
from apps.users.models import PasswordResetToken, User
from apps.users.services.password_reset import (
    RESET_TOKEN_TTL_HOURS,
    confirm_password_reset,
    generate_token,
    request_password_reset,
)


STRONG_PASSWORD = 'My$tr0ngP@ssw0rd!'


class BaseUserTestCase(TestCase):

    def setUp(self):
        mail.outbox = []
        self.user = User.objects.create_user(
            email='user@test.com',
            password='oldpassword123456',
            name='User Test',
            role='TEACHER',
            position='Teacher',
            telephone='11111111111',
        )


class GenerateTokenTests(TestCase):

    def test_returns_plain_and_hash(self):
        plain, hashed = generate_token()
        self.assertTrue(plain)
        self.assertTrue(hashed)
        self.assertNotEqual(plain, hashed)

    def test_hash_is_sha256_of_plain(self):
        plain, hashed = generate_token()
        expected = hashlib.sha256(plain.encode()).hexdigest()
        self.assertEqual(hashed, expected)

    def test_tokens_are_unique(self):
        p1, _ = generate_token()
        p2, _ = generate_token()
        self.assertNotEqual(p1, p2)

    def test_plain_has_sufficient_entropy(self):
        plain, _ = generate_token()
        # token_urlsafe(32) → 43 chars base64url
        self.assertGreaterEqual(len(plain), 40)


class RequestPasswordResetTests(BaseUserTestCase):

    def test_existing_email_creates_token(self):
        token = request_password_reset(self.user.email)
        self.assertIsNotNone(token)
        self.assertEqual(token.user, self.user)
        self.assertFalse(token.is_used)
        self.assertFalse(token.is_expired)

    def test_nonexistent_email_returns_none(self):
        result = request_password_reset('naoexiste@test.com')
        self.assertIsNone(result)
        self.assertEqual(PasswordResetToken.objects.count(), 0)

    def test_inactive_user_returns_none(self):
        self.user.is_active = False
        self.user.save()
        result = request_password_reset(self.user.email)
        self.assertIsNone(result)

    def test_case_insensitive_email(self):
        token = request_password_reset(self.user.email.upper())
        self.assertIsNotNone(token)

    def test_creates_notification_log(self):
        request_password_reset(self.user.email)
        self.assertTrue(
            NotificationLog.objects.filter(
                recipient=self.user.email,
                template='password_reset',
                status='SENT',
            ).exists()
        )

    def test_sends_email_to_correct_recipient(self):
        request_password_reset(self.user.email)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.user.email])

    def test_email_contains_reset_url_with_token(self):
        token = request_password_reset(self.user.email)
        html = mail.outbox[0].alternatives[0][0]
        self.assertIn('reset-password?token=', html)
        # Confirma que o hash está no banco (comparando pelo objeto)
        self.assertEqual(token.token_hash, hashlib.sha256(
            self._extract_plain_token(html).encode()
        ).hexdigest())

    def _extract_plain_token(self, html):
        import re
        return re.search(r'token=([A-Za-z0-9_-]+)', html).group(1)

    def test_invalidates_previous_unused_tokens(self):
        t1 = request_password_reset(self.user.email)
        t2 = request_password_reset(self.user.email)
        t1.refresh_from_db()
        self.assertTrue(t1.is_used)
        self.assertFalse(t2.is_used)

    def test_preserves_already_used_tokens(self):
        """Um token já usado não deve ter seu used_at sobrescrito."""
        t1 = request_password_reset(self.user.email)
        original_used = timezone.now() - timedelta(days=1)
        t1.used_at = original_used
        t1.save()

        request_password_reset(self.user.email)
        t1.refresh_from_db()
        self.assertEqual(t1.used_at, original_used)


class ConfirmPasswordResetTests(BaseUserTestCase):

    def setUp(self):
        super().setUp()
        self.token_obj = request_password_reset(self.user.email)
        self.token_plain = self._extract_plain_from_email()

    def _extract_plain_from_email(self):
        import re
        html = mail.outbox[0].alternatives[0][0]
        return re.search(r'token=([A-Za-z0-9_-]+)', html).group(1)

    def test_valid_token_changes_password(self):
        confirm_password_reset(self.token_plain, STRONG_PASSWORD)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(STRONG_PASSWORD))

    def test_valid_token_marks_token_as_used(self):
        confirm_password_reset(self.token_plain, STRONG_PASSWORD)
        self.token_obj.refresh_from_db()
        self.assertTrue(self.token_obj.is_used)

    def test_token_cannot_be_reused(self):
        confirm_password_reset(self.token_plain, STRONG_PASSWORD)
        with self.assertRaises(ValidationError) as ctx:
            confirm_password_reset(self.token_plain, 'An0th3r$tr0ng!')
        self.assertIn('já foi utilizado', str(ctx.exception))

    def test_invalid_token_raises(self):
        with self.assertRaises(ValidationError) as ctx:
            confirm_password_reset('invalido-xyz', STRONG_PASSWORD)
        self.assertIn('Token inválido', str(ctx.exception))

    def test_expired_token_raises(self):
        self.token_obj.expires_at = timezone.now() - timedelta(hours=1)
        self.token_obj.save()
        with self.assertRaises(ValidationError) as ctx:
            confirm_password_reset(self.token_plain, STRONG_PASSWORD)
        self.assertIn('expirado', str(ctx.exception).lower())

    def test_inactive_user_raises(self):
        self.user.is_active = False
        self.user.save()
        with self.assertRaises(ValidationError) as ctx:
            confirm_password_reset(self.token_plain, STRONG_PASSWORD)
        self.assertIn('inativo', str(ctx.exception).lower())

    def test_weak_password_raises(self):
        with self.assertRaises(ValidationError):
            confirm_password_reset(self.token_plain, '123')

    def test_password_similar_to_email_raises(self):
        with self.assertRaises(ValidationError):
            confirm_password_reset(self.token_plain, 'user@test.com')

    def test_password_is_actually_changed(self):
        old_hash = self.user.password
        confirm_password_reset(self.token_plain, STRONG_PASSWORD)
        self.user.refresh_from_db()
        self.assertNotEqual(self.user.password, old_hash)