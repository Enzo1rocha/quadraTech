from django.test import TestCase

from apps.venues.models import Venue, VenueStatus, VenueType


class VenueModelTests(TestCase):

    def setUp(self):
        self.vt = VenueType.objects.create(name='Quadra Poliesportiva')
        self.status_op = VenueStatus.objects.create(name=VenueStatus.OPERATIONAL)
        self.status_mt = VenueStatus.objects.create(name=VenueStatus.MAINTENANCE)
        self.status_bl = VenueStatus.objects.create(name=VenueStatus.BLOCKED)

    def _venue(self, **overrides):
        defaults = {
            'name': 'Quadra 1',
            'icon': '🏀',
            'venue_type': self.vt,
            'venue_status': self.status_op,
        }
        defaults.update(overrides)
        return Venue.objects.create(**defaults)

    def test_is_active_default_true(self):
        v = self._venue()
        self.assertTrue(v.is_active)

    def test_is_reservable_active_and_operational(self):
        v = self._venue()
        self.assertTrue(v.is_reservable)

    def test_is_reservable_false_when_maintenance(self):
        v = self._venue(venue_status=self.status_mt)
        self.assertFalse(v.is_reservable)

    def test_is_reservable_false_when_blocked(self):
        v = self._venue(venue_status=self.status_bl)
        self.assertFalse(v.is_reservable)

    def test_is_reservable_false_when_inactive(self):
        v = self._venue(is_active=False)
        self.assertFalse(v.is_reservable)

    def test_is_reservable_false_when_inactive_and_maintenance(self):
        v = self._venue(is_active=False, venue_status=self.status_mt)
        self.assertFalse(v.is_reservable)
