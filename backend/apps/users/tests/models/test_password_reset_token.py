from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.users.models import PasswordResetToken, User


class PasswordResetTokenModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email='user@test.com',
            password='x',
            name='User',
            role='TEACHER',
            position='Teacher',
            telephone='11111111111',
        )

    def _make_token(self, *, expires_offset=timedelta(hours=1), used_at=None):
        return PasswordResetToken.objects.create(
            user=self.user,
            token_hash='a' * 64,
            expires_at=timezone.now() + expires_offset,
            used_at=used_at,
        )

    def test_create_token(self):
        token = self._make_token()
        self.assertIsNotNone(token.id)
        self.assertIsNotNone(token.created_at)
        self.assertIsNone(token.used_at)

    def test_is_expired_when_past(self):
        token = self._make_token(expires_offset=timedelta(hours=-1))
        self.assertTrue(token.is_expired)

    def test_is_not_expired_when_future(self):
        token = self._make_token(expires_offset=timedelta(hours=1))
        self.assertFalse(token.is_expired)

    def test_is_used_when_used_at_set(self):
        token = self._make_token(used_at=timezone.now())
        self.assertTrue(token.is_used)

    def test_is_not_used_when_used_at_null(self):
        token = self._make_token(used_at=None)
        self.assertFalse(token.is_used)

    def test_is_valid_when_fresh_and_unused(self):
        token = self._make_token()
        self.assertTrue(token.is_valid)

    def test_is_invalid_when_expired(self):
        token = self._make_token(expires_offset=timedelta(hours=-1))
        self.assertFalse(token.is_valid)

    def test_is_invalid_when_used(self):
        token = self._make_token(used_at=timezone.now())
        self.assertFalse(token.is_valid)

    def test_str_representation(self):
        token = self._make_token()
        self.assertIn(self.user.email, str(token))

    def test_token_hash_is_unique(self):
        from django.db import IntegrityError
        self._make_token()
        with self.assertRaises(IntegrityError):
            PasswordResetToken.objects.create(
                user=self.user,
                token_hash='a' * 64,  # mesmo hash
                expires_at=timezone.now() + timedelta(hours=1),
            )

    def test_cascade_delete_with_user(self):
        self._make_token()
        self.assertEqual(PasswordResetToken.objects.count(), 1)
        self.user.delete()
        self.assertEqual(PasswordResetToken.objects.count(), 0)
