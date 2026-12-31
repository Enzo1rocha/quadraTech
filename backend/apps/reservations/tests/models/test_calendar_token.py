from django.db import IntegrityError
from django.test import TestCase

from apps.reservations.models import CalendarSubscriptionToken
from apps.users.models import User


class CalendarTokenModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email='u@t.com', password='x', name='U',
            role='TEACHER', position='P', telephone='1',
        )
        self.user2 = User.objects.create_user(
            email='u2@t.com', password='x', name='U2',
            role='TEACHER', position='P', telephone='2',
        )

    def test_create_token(self):
        token = CalendarSubscriptionToken.objects.create(
            user=self.user, token='a' * 64,
        )
        self.assertIsNotNone(token.id)
        self.assertTrue(token.is_active)
        self.assertIsNone(token.revoked_at)

    def test_unique_token(self):
        CalendarSubscriptionToken.objects.create(
            user=self.user, token='dup' * 21 + 'a',
        )
        with self.assertRaises(IntegrityError):
            CalendarSubscriptionToken.objects.create(
                user=self.user2, token='dup' * 21 + 'a',
            )

    def test_only_one_active_per_user(self):
        CalendarSubscriptionToken.objects.create(
            user=self.user, token='a' * 64,
        )
        with self.assertRaises(IntegrityError):
            CalendarSubscriptionToken.objects.create(
                user=self.user, token='b' * 64,
            )

    def test_revoked_allows_new_active(self):
        t1 = CalendarSubscriptionToken.objects.create(
            user=self.user, token='a' * 64,
        )
        t1.revoke()
        t2 = CalendarSubscriptionToken.objects.create(
            user=self.user, token='b' * 64,
        )
        self.assertTrue(t2.is_active)
        self.assertFalse(t1.is_active)

    def test_two_users_can_each_have_active(self):
        t1 = CalendarSubscriptionToken.objects.create(
            user=self.user, token='a' * 64,
        )
        t2 = CalendarSubscriptionToken.objects.create(
            user=self.user2, token='b' * 64,
        )
        self.assertTrue(t1.is_active)
        self.assertTrue(t2.is_active)

    def test_revoke_sets_timestamp(self):
        t = CalendarSubscriptionToken.objects.create(
            user=self.user, token='a' * 64,
        )
        t.revoke()
        t.refresh_from_db()
        self.assertFalse(t.is_active)
        self.assertIsNotNone(t.revoked_at)

    def test_str_active_vs_revoked(self):
        t = CalendarSubscriptionToken.objects.create(
            user=self.user, token='a' * 64,
        )
        self.assertIn('active', str(t))
        t.revoke()
        self.assertIn('revoked', str(t))
