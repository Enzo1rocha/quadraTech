from datetime import date, time, timedelta
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.materials.models import Material
from apps.reservations.models import Reservation, ReservationMaterial
from apps.reservations.services import cancel_reservation
from apps.users.models import User
from apps.venues.models import Venue, VenueStatus, VenueType


class BaseCancelTest(TestCase):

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

    def _make_reservation(self, **overrides):
        defaults = {
            'user': self.teacher,
            'venue': self.venue,
            'reservation_date': timezone.now().date() + timedelta(days=5),
            'start_time': time(14, 0),
            'end_time': time(15, 0),
            'status': Reservation.StatusChoices.SCHEDULED,
        }
        defaults.update(overrides)
        return Reservation.objects.create(**defaults)


class CancelBehaviorTests(BaseCancelTest):

    def test_sets_cancel_reason(self):
        r = self._make_reservation()
        cancel_reservation(r, self.teacher, reason='MANUAL')
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.StatusChoices.CANCELED)
        self.assertEqual(r.cancel_reason, 'MANUAL')

    def test_reason_default_is_manual(self):
        r = self._make_reservation()
        cancel_reservation(r, self.teacher)
        r.refresh_from_db()
        self.assertEqual(r.cancel_reason, 'MANUAL')

    def test_custom_reason(self):
        r = self._make_reservation()
        cancel_reservation(r, self.teacher, reason='SERIES_CANCELED')
        r.refresh_from_db()
        self.assertEqual(r.cancel_reason, 'SERIES_CANCELED')

    def test_cannot_cancel_already_canceled(self):
        r = self._make_reservation()
        cancel_reservation(r, self.teacher)
        with self.assertRaises(ValidationError):
            cancel_reservation(r, self.teacher)

    def test_cannot_cancel_done(self):
        r = self._make_reservation(status=Reservation.StatusChoices.DONE)
        with self.assertRaises(ValidationError):
            cancel_reservation(r, self.teacher)

    def test_cannot_cancel_past_reservation(self):
        r = self._make_reservation(
            reservation_date=timezone.now().date() - timedelta(days=1),
        )
        with self.assertRaises(ValidationError):
            cancel_reservation(r, self.teacher)

    def test_can_cancel_ongoing(self):
        """Se a reserva está ONGOING (entre start e end), pode cancelar."""
        now = timezone.now()
        r = self._make_reservation(
            reservation_date=now.date(),
            start_time=(now - timedelta(minutes=30)).time(),
            end_time=(now + timedelta(minutes=30)).time(),
            status=Reservation.StatusChoices.ONGOING,
        )
        cancel_reservation(r, self.teacher)
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.StatusChoices.CANCELED)


class CancelMaterialReturnTests(BaseCancelTest):

    def setUp(self):
        super().setUp()
        self.material = Material.objects.create(
            name='Bola', icon='@', total_quantity=10, available_quantity=10,
        )
        self.reservation = self._make_reservation()
        self.rm = ReservationMaterial.objects.create(
            reservation=self.reservation,
            material=self.material,
            quantity=3,
        )
        # Simula que 3 unidades estão em uso
        self.material.available_quantity = 7
        self.material.save()

    def test_available_quantity_restored(self):
        cancel_reservation(self.reservation, self.teacher)
        self.material.refresh_from_db()
        self.assertEqual(self.material.available_quantity, 10)

    def test_return_status_set_to_auto(self):
        cancel_reservation(self.reservation, self.teacher)
        self.rm.refresh_from_db()
        self.assertEqual(
            self.rm.return_status,
            ReservationMaterial.ReturnStatus.AUTO,
        )

    def test_returned_at_is_set(self):
        cancel_reservation(self.reservation, self.teacher)
        self.rm.refresh_from_db()
        self.assertIsNotNone(self.rm.returned_at)

    def test_multiple_materials_all_returned(self):
        m2 = Material.objects.create(
            name='Coletes', icon='@', total_quantity=20, available_quantity=15,
        )
        ReservationMaterial.objects.create(
            reservation=self.reservation, material=m2, quantity=5,
        )
        cancel_reservation(self.reservation, self.teacher)
        self.material.refresh_from_db()
        m2.refresh_from_db()
        self.assertEqual(self.material.available_quantity, 10)
        self.assertEqual(m2.available_quantity, 20)