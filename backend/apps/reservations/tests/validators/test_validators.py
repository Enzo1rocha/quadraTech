from datetime import date, time
from django.test import TestCase
from rest_framework.exceptions import ValidationError

from apps.reservations.validators import (
    check_time_overlap,
    validate_venue_status,
)
from apps.users.models import User
from apps.venues.models import Venue, VenueStatus, VenueType


class ValidateVenueStatusTests(TestCase):

    def setUp(self):
        self.vt = VenueType.objects.create(name='Quadra')
        self.status_op = VenueStatus.objects.create(name=VenueStatus.OPERATIONAL)
        self.status_mt = VenueStatus.objects.create(name=VenueStatus.MAINTENANCE)
        self.status_bl = VenueStatus.objects.create(name=VenueStatus.BLOCKED)

    def _venue(self, status):
        return Venue.objects.create(
            name='Q', icon='@', venue_type=self.vt, venue_status=status,
        )

    def test_operational_passes(self):
        validate_venue_status(self._venue(self.status_op))

    def test_maintenance_fails(self):
        with self.assertRaises(ValidationError):
            validate_venue_status(self._venue(self.status_mt))

    def test_blocked_fails(self):
        with self.assertRaises(ValidationError):
            validate_venue_status(self._venue(self.status_bl))


class CheckTimeOverlapTests(TestCase):

    def test_no_overlap_when_empty(self):
        from apps.reservations.models import Reservation
        self.assertFalse(check_time_overlap(
            Reservation.objects.none(), time(10, 0), time(11, 0),
        ))