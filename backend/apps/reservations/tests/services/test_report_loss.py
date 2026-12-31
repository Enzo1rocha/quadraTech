from datetime import time, timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.materials.models import Material
from apps.reservations.models import Reservation, ReservationMaterial
from apps.reservations.services import report_material_loss
from apps.users.models import User
from apps.venues.models import Venue, VenueStatus, VenueType


class BaseLossTest(TestCase):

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
        self.reservation = Reservation.objects.create(
            user=self.teacher, venue=self.venue,
            reservation_date=timezone.now().date() + timedelta(days=5),
            start_time=time(14, 0), end_time=time(15, 0),
        )
        self.rm = ReservationMaterial.objects.create(
            reservation=self.reservation, material=self.material, quantity=3,
        )


class FullReportTests(BaseLossTest):

    def test_full_lost(self):
        report_material_loss(
            self.reservation, self.material.id, 3,
            ReservationMaterial.ReturnStatus.LOST, self.teacher,
        )
        self.material.refresh_from_db()
        self.rm.refresh_from_db()
        self.assertEqual(self.material.total_quantity, 7)
        self.assertEqual(self.material.available_quantity, 7)  # não muda
        self.assertEqual(self.rm.return_status, ReservationMaterial.ReturnStatus.LOST)

    def test_full_damaged(self):
        report_material_loss(
            self.reservation, self.material.id, 3,
            ReservationMaterial.ReturnStatus.DAMAGED, self.teacher,
        )
        self.material.refresh_from_db()
        self.assertEqual(self.material.total_quantity, 7)


class PartialReportTests(BaseLossTest):

    def test_partial_creates_split(self):
        report_material_loss(
            self.reservation, self.material.id, 1,
            ReservationMaterial.ReturnStatus.LOST, self.teacher,
        )
        # 2 ReservationMaterial rows: 1 LOST + 2 PENDING
        rows = ReservationMaterial.objects.filter(reservation=self.reservation)
        self.assertEqual(rows.count(), 2)

        lost = rows.get(return_status=ReservationMaterial.ReturnStatus.LOST)
        pending = rows.get(return_status=ReservationMaterial.ReturnStatus.PENDING)
        self.assertEqual(lost.quantity, 1)
        self.assertEqual(pending.quantity, 2)
        self.material.refresh_from_db()
        self.assertEqual(self.material.total_quantity, 9)

    def test_partial_then_report_rest(self):
        # Reporta 1 LOST
        report_material_loss(
            self.reservation, self.material.id, 1,
            ReservationMaterial.ReturnStatus.LOST, self.teacher,
        )
        # Reporta 2 LOST do restante
        report_material_loss(
            self.reservation, self.material.id, 2,
            ReservationMaterial.ReturnStatus.LOST, self.teacher,
        )
        self.material.refresh_from_db()
        self.assertEqual(self.material.total_quantity, 7)


class ValidationTests(BaseLossTest):

    def test_invalid_status_rejected(self):
        with self.assertRaises(ValidationError):
            report_material_loss(
                self.reservation, self.material.id, 1,
                'AUTO', self.teacher,  # não é LOST/DAMAGED
            )

    def test_quantity_exceeds_reserved(self):
        with self.assertRaises(ValidationError) as ctx:
            report_material_loss(
                self.reservation, self.material.id, 5,
                ReservationMaterial.ReturnStatus.LOST, self.teacher,
            )
        self.assertIn('excede', str(ctx.exception).lower())

    def test_quantity_zero_rejected(self):
        with self.assertRaises(ValidationError):
            report_material_loss(
                self.reservation, self.material.id, 0,
                ReservationMaterial.ReturnStatus.LOST, self.teacher,
            )

    def test_cannot_report_on_done(self):
        self.reservation.status = Reservation.StatusChoices.DONE
        self.reservation.save()
        with self.assertRaises(ValidationError):
            report_material_loss(
                self.reservation, self.material.id, 1,
                ReservationMaterial.ReturnStatus.LOST, self.teacher,
            )

    def test_cannot_report_material_not_in_reservation(self):
        other = Material.objects.create(
            name='Outro', icon='@', total_quantity=5, available_quantity=5,
        )
        with self.assertRaises(ValidationError) as ctx:
            report_material_loss(
                self.reservation, other.id, 1,
                ReservationMaterial.ReturnStatus.LOST, self.teacher,
            )
        self.assertIn('não está', str(ctx.exception).lower())

    def test_cannot_report_already_processed(self):
        report_material_loss(
            self.reservation, self.material.id, 3,
            ReservationMaterial.ReturnStatus.LOST, self.teacher,
        )
        with self.assertRaises(ValidationError) as ctx:
            report_material_loss(
                self.reservation, self.material.id, 3,
                ReservationMaterial.ReturnStatus.LOST, self.teacher,
            )
        self.assertIn('já foi processado', str(ctx.exception).lower())
