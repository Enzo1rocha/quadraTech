from rest_framework import status

from apps.activity_logs.models import ActivityLog
from apps.venues.tests.views.test_venue_crud import VenueBaseTestCase


class VenueActivityLogTests(VenueBaseTestCase):

    def test_create_logs_activity(self):
        self._authenticate(self.admin)
        response = self.client.post('/api/venues/', self._payload())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            ActivityLog.objects.filter(
                action_type=ActivityLog.ActionChoices.CREATE,
                entity_type=ActivityLog.EntityChoices.VENUE,
                user=self.admin,
            ).exists()
        )

    def test_update_logs_activity(self):
        venue = self._venue()
        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{venue.id}/',
            {'name': 'Renamed'},
        )
        self.assertTrue(
            ActivityLog.objects.filter(
                action_type=ActivityLog.ActionChoices.UPDATE,
                entity_type=ActivityLog.EntityChoices.VENUE,
                entity_id=venue.id,
            ).exists()
        )

    def test_update_log_description_includes_changes(self):
        venue = self._venue()
        self._authenticate(self.admin)
        self.client.patch(f'/api/venues/{venue.id}/', {'name': 'NewName'})
        log = ActivityLog.objects.filter(
            action_type=ActivityLog.ActionChoices.UPDATE,
            entity_type=ActivityLog.EntityChoices.VENUE,
        ).first()
        self.assertIn('NewName', log.description)

    def test_delete_logs_activity(self):
        venue = self._venue()
        self._authenticate(self.admin)
        self.client.delete(f'/api/venues/{venue.id}/')
        self.assertTrue(
            ActivityLog.objects.filter(
                action_type=ActivityLog.ActionChoices.DELETE,
                entity_type=ActivityLog.EntityChoices.VENUE,
                entity_id=venue.id,
            ).exists()
        )

    def test_support_status_change_logs(self):
        venue = self._venue()
        self._authenticate(self.support)
        self.client.patch(
            f'/api/venues/{venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        self.assertTrue(
            ActivityLog.objects.filter(
                action_type=ActivityLog.ActionChoices.UPDATE,
                entity_type=ActivityLog.EntityChoices.VENUE,
                entity_id=venue.id,
                user=self.support,
            ).exists()
        )
