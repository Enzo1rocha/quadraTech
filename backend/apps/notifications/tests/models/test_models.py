from django.test import TestCase

from apps.notifications.models import NotificationLog


class NotificationLogModelTests(TestCase):

    def test_create_sent_log(self):
        log = NotificationLog.objects.create(
            channel=NotificationLog.Channel.EMAIL,
            recipient='user@test.com',
            template='password_reset',
            status=NotificationLog.Status.SENT,
        )
        self.assertIsNotNone(log.id)
        self.assertIsNotNone(log.created_at)
        self.assertEqual(log.status, 'SENT')

    def test_default_error_is_empty_string(self):
        log = NotificationLog.objects.create(
            channel='EMAIL',
            recipient='a@b.com',
            template='new_user',
            status='SENT',
        )
        self.assertEqual(log.error, '')

    def test_metadata_json_roundtrip(self):
        log = NotificationLog.objects.create(
            channel='EMAIL',
            recipient='a@b.com',
            template='new_user',
            status='SENT',
            metadata={'context_keys': ['name', 'email']},
        )
        log.refresh_from_db()
        self.assertEqual(log.metadata, {'context_keys': ['name', 'email']})

    def test_str_representation(self):
        log = NotificationLog.objects.create(
            channel='EMAIL',
            recipient='user@test.com',
            template='password_reset',
            status='FAILED',
        )
        self.assertEqual(str(log), 'EMAIL → user@test.com (FAILED)')

    def test_ordering_newest_first(self):
        old = NotificationLog.objects.create(
            channel='EMAIL', recipient='a@b.com',
            template='t1', status='SENT',
        )
        new = NotificationLog.objects.create(
            channel='EMAIL', recipient='b@b.com',
            template='t2', status='SENT',
        )
        logs = list(NotificationLog.objects.all())
        self.assertEqual(logs[0].id, new.id)
        self.assertEqual(logs[1].id, old.id)
