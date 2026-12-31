import uuid
from datetime import time, timedelta

from django.test import TestCase
from django.utils import timezone

from apps.materials.models import Material
from apps.reservations.models import Reservation, ReservationMaterial
from apps.reservations.services import cancel_series
from apps.users.models import User
from apps.venues.models import Venue, VenueStatus, VenueType


class BaseSeriesTest(TestCase):

    def setUp(self):
        self.teacher = User.objects.create_user(
            email='t@t.com', password='x', name='T', role='TEACHER',
            position='P', telephone='1',
        )
        vt = VenueType.objects.create(name='Q')
        vs = VenueStatus.objects.create(name=VenueStatus.OPERATIONAL)
        self.venue = Venue.objects.create(
            name='V1', icon='@', venue_type=vt, venue_status=vs,
        )
        self.group = uuid.uuid4()

    def _make(self, days_ahead, **overrides):
        defaults = {
            'user': self.teacher, 'venue': self.venue,
            'reservation_date': timezone.now().date() + timedelta(days=days_ahead),
            'start_time': time(14, 0), 'end_time': time(15, 0),
            'recurrence_group': self.group,
            'is_recurring': True,
        }
        defaults.update(overrides)
        return Reservation.objects.create(**defaults)


class CancelSeriesBehaviorTests(BaseSeriesTest):

    def test_cancels_all_scheduled_from_date(self):
        r1 = self._make(5)
        r2 = self._make(10)
        r3 = self._make(15)
        result = cancel_series(
            self.group, timezone.now().date(), self.teacher,
        )
        self.assertEqual(result['cancelled_count'], 3)
        for r in (r1, r2, r3):
            r.refresh_from_db()
            self.assertEqual(r.status, Reservation.StatusChoices.CANCELED)
            self.assertEqual(r.cancel_reason, 'SERIES_CANCELED')

    def test_preserves_before_from_date(self):
        past = self._make(-5)
        future = self._make(5)
        result = cancel_series(
            self.group, timezone.now().date(), self.teacher,
        )
        self.assertEqual(result['cancelled_count'], 1)
        past.refresh_from_db()
        future.refresh_from_db()
        self.assertEqual(past.status, Reservation.StatusChoices.SCHEDULED)
        self.assertEqual(future.status, Reservation.StatusChoices.CANCELED)

    def test_ignores_already_canceled(self):
        result = cancel_series(
            self.group, timezone.now().date(), self.teacher,
        )
        self.assertEqual(result['cancelled_count'], 0)

    def test_ignores_done(self):
        result = cancel_series(
            self.group, timezone.now().date(), self.teacher,
        )
        self.assertEqual(result['cancelled_count'], 0)

    def test_ignores_ongoing(self):
        result = cancel_series(
            self.group, timezone.now().date(), self.teacher,
        )
        self.assertEqual(result['cancelled_count'], 0)

    def test_returns_recurrence_group(self):
        result = cancel_series(
            self.group, timezone.now().date(), self.teacher,
        )
        self.assertEqual(result['recurrence_group'], str(self.group))

    def test_returns_cancelled_list(self):
        r1 = self._make(5)
        r2 = self._make(10)
        result = cancel_series(
            self.group, timezone.now().date(), self.teacher,
        )
        ids = {c['id'] for c in result['cancelled']}
        self.assertIn(str(r1.id), ids)
        self.assertIn(str(r2.id), ids)

    def test_materials_returned(self):
        material = Material.objects.create(
            name='Bola', icon='@', total_quantity=10, available_quantity=10,
        )
        r = self._make(5)
        ReservationMaterial.objects.create(
            reservation=r, material=material, quantity=3,
        )
        material.available_quantity = 7
        material.save()

        cancel_series(self.group, timezone.now().date(), self.teacher)
        material.refresh_from_db()
        self.assertEqual(material.available_quantity, 10)

    def test_empty_group_returns_zero(self):
        result = cancel_series(
            uuid.uuid4(), timezone.now().date(), self.teacher,
        )
        self.assertEqual(result['cancelled_count'], 0)
        self.assertEqual(result['cancelled'], [])
