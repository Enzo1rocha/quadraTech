from rest_framework import status

from apps.activity_logs.models import ActivityLog
from apps.classes.tests.base import ClassesBaseTestCase


class ClassActivityLogTests(ClassesBaseTestCase):

    def test_create_logs_activity(self):
        self._authenticate(self.admin)
        response = self.client.post('/api/classes/', self._class_payload())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            ActivityLog.objects.filter(
                action_type=ActivityLog.ActionChoices.CREATE,
                entity_type=ActivityLog.EntityChoices.CLASS,
                user=self.admin,
            ).exists()
        )

    def test_update_logs_activity(self):
        c = self._class()
        self._authenticate(self.admin)
        self.client.patch(
            f'/api/classes/{c.id}/', {'course_name': 'Novo'},
        )
        self.assertTrue(
            ActivityLog.objects.filter(
                action_type=ActivityLog.ActionChoices.UPDATE,
                entity_type=ActivityLog.EntityChoices.CLASS,
                entity_id=c.id,
            ).exists()
        )

    def test_delete_logs_activity(self):
        c = self._class()
        self._authenticate(self.admin)
        self.client.delete(f'/api/classes/{c.id}/')
        self.assertTrue(
            ActivityLog.objects.filter(
                action_type=ActivityLog.ActionChoices.DELETE,
                entity_type=ActivityLog.EntityChoices.CLASS,
                entity_id=c.id,
            ).exists()
        )

    def test_update_log_includes_acronym_change(self):
        c = self._class(acronym_and_year='OLD-2026')
        self._authenticate(self.admin)
        self.client.patch(
            f'/api/classes/{c.id}/', {'acronym_and_year': 'NEW-2026'},
        )
        log = ActivityLog.objects.filter(
            action_type=ActivityLog.ActionChoices.UPDATE,
            entity_type=ActivityLog.EntityChoices.CLASS,
            entity_id=c.id,
        ).first()
        self.assertIsNotNone(log)
        self.assertIn('OLD-2026', log.description)
        self.assertIn('NEW-2026', log.description)


class ShiftActivityLogTests(ClassesBaseTestCase):

    def test_create_shift_logs_activity(self):
        from apps.classes.models import ClassShift
        ClassShift.objects.filter(name='INTEGRAL').delete()
        self._authenticate(self.admin)
        response = self.client.post(
            '/api/class-shifts/', {'name': 'INTEGRAL'},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            ActivityLog.objects.filter(
                action_type=ActivityLog.ActionChoices.CREATE,
                entity_type=ActivityLog.EntityChoices.CLASS_SHIFT,
                user=self.admin,
            ).exists()
        )

    def test_update_shift_logs_activity(self):
        self._authenticate(self.admin)
        # Renomeia MORNING → AFTERNOON (após deletar AFTERNOON)
        from apps.classes.models import ClassShift
        ClassShift.objects.filter(name='AFTERNOON').delete()
        self.client.patch(
            f'/api/class-shifts/{self.shift_morning.id}/',
            {'name': 'AFTERNOON'},
        )
        self.assertTrue(
            ActivityLog.objects.filter(
                action_type=ActivityLog.ActionChoices.UPDATE,
                entity_type=ActivityLog.EntityChoices.CLASS_SHIFT,
                entity_id=self.shift_morning.id,
            ).exists()
        )

    def test_delete_shift_logs_activity(self):
        unused = self.shift_integral
        entity_id = unused.id
        self._authenticate(self.admin)
        self.client.delete(f'/api/class-shifts/{entity_id}/')
        self.assertTrue(
            ActivityLog.objects.filter(
                action_type=ActivityLog.ActionChoices.DELETE,
                entity_type=ActivityLog.EntityChoices.CLASS_SHIFT,
                entity_id=entity_id,
            ).exists()
        )
