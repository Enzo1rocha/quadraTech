from datetime import time, timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.materials.models import Material
from apps.reservations.models import Reservation, ReservationMaterial
from apps.reservations.services import confirm_early_return
from apps.users.models import User
from apps.venues.models import Venue, VenueStatus, VenueType


class BaseEarlyReturnTest(TestCase):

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
        self.material = Material.objects.create(
            name='Bola', icon='@', total_quantity=10, available_quantity=7,
        )

    def _make(self, **overrides):
        defaults = {
            'user': self.teacher, 'venue': self.venue,
            'reservation_date': timezone.now().date() + timedelta(days=5),
            'start_time': time(14, 0), 'end_time': time(15, 0),
            'status': Reservation.StatusChoices.SCHEDULED,
        }
        defaults.update(overrides)
        r = Reservation.objects.create(**defaults)
        ReservationMaterial.objects.create(
            reservation=r, material=self.material, quantity=3,
        )
        return r


class EarlyReturnBehaviorTests(BaseEarlyReturnTest):

    def test_confirms_for_scheduled(self):
        r = self._make()
        confirm_early_return(r, self.teacher)
        self.material.refresh_from_db()
        self.assertEqual(self.material.available_quantity, 10)

    def test_confirms_for_ongoing(self):
        r = self._make(status=Reservation.StatusChoices.ONGOING)
        confirm_early_return(r, self.teacher)
        self.material.refresh_from_db()
        self.assertEqual(self.material.available_quantity, 10)

    def test_marks_material_confirmed(self):
        r = self._make()
        confirm_early_return(r, self.teacher)
        rm = ReservationMaterial.objects.get(reservation=r)
        self.assertEqual(
            rm.return_status, ReservationMaterial.ReturnStatus.CONFIRMED,
        )
        self.assertIsNotNone(rm.returned_at)

    def test_cannot_confirm_done(self):
        r = self._make(status=Reservation.StatusChoices.DONE)
        with self.assertRaises(ValidationError):
            confirm_early_return(r, self.teacher)

    def test_cannot_confirm_canceled(self):
        r = self._make(status=Reservation.StatusChoices.CANCELED)
        with self.assertRaises(ValidationError):
            confirm_early_return(r, self.teacher)

    def test_cannot_confirm_twice(self):
        r = self._make()
        confirm_early_return(r, self.teacher)
        with self.assertRaises(ValidationError) as ctx:
            confirm_early_return(r, self.teacher)
        self.assertIn('pendentes', str(ctx.exception).lower())

    def test_cannot_confirm_reservation_without_materials(self):
        r = Reservation.objects.create(
            user=self.teacher, venue=self.venue,
            reservation_date=timezone.now().date() + timedelta(days=5),
            start_time=time(14, 0), end_time=time(15, 0),
        )
        with self.assertRaises(ValidationError):
            confirm_early_return(r, self.teacher)
