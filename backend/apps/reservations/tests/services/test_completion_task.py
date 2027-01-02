from datetime import time, timedelta

from django.test import TestCase
from django.utils import timezone

from apps.materials.models import Material
from apps.reservations.models import Reservation, ReservationMaterial
from apps.reservations.services import complete_finished_reservations
from apps.users.models import User
from apps.venues.models import Venue, VenueStatus, VenueType


class BaseCompletionTest(TestCase):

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

    def _make(self, day_offset, start_h, end_h, **overrides):
        d = timezone.now().date() + timedelta(days=day_offset)
        defaults = {
            'user': self.teacher, 'venue': self.venue,
            'reservation_date': d,
            'start_time': time(start_h, 0),
            'end_time': time(end_h, 0),
            'status': Reservation.StatusChoices.SCHEDULED,
        }
        defaults.update(overrides)
        return Reservation.objects.create(**defaults)


class CompletionStateTests(BaseCompletionTest):

    def test_future_reservation_stays_scheduled(self):
        r = self._make(day_offset=5, start_h=10, end_h=11)
        result = complete_finished_reservations()
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.StatusChoices.SCHEDULED)
        self.assertEqual(result['started'], 0)
        self.assertEqual(result['completed'], 0)

    def test_reservation_in_progress_becomes_ongoing(self):
        """start_time no passado, end_time no futuro → ONGOING."""
        now = timezone.localtime(timezone.now())
        r = Reservation.objects.create(
            user=self.teacher, venue=self.venue,
            reservation_date=now.date(),
            start_time=(now - timedelta(minutes=30)).time(),
            end_time=(now + timedelta(minutes=30)).time(),
        )
        result = complete_finished_reservations()
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.StatusChoices.ONGOING)
        self.assertEqual(result['started'], 1)

    def test_ongoing_reservation_becomes_done(self):
        now = timezone.localtime(timezone.now())
        r = Reservation.objects.create(
            user=self.teacher, venue=self.venue,
            reservation_date=now.date(),
            start_time=(now - timedelta(minutes=90)).time(),
            end_time=(now - timedelta(minutes=30)).time(),
            status=Reservation.StatusChoices.ONGOING,
        )
        result = complete_finished_reservations()
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.StatusChoices.DONE)
        self.assertEqual(result['completed'], 1)

    def test_scheduled_past_reservation_goes_direct_to_done(self):
        """Task atrasada: reserva inteira no passado pulou ONGOING."""
        r = self._make(day_offset=-1, start_h=10, end_h=11)
        complete_finished_reservations()
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.StatusChoices.DONE)

    def test_canceled_reservation_untouched(self):
        r = self._make(
            day_offset=-1, start_h=10, end_h=11,
            status=Reservation.StatusChoices.CANCELED,
        )
        complete_finished_reservations()
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.StatusChoices.CANCELED)

    def test_done_reservation_untouched(self):
        r = self._make(
            day_offset=-1, start_h=10, end_h=11,
            status=Reservation.StatusChoices.DONE,
        )
        complete_finished_reservations()
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.StatusChoices.DONE)


class CompletionMaterialReturnTests(BaseCompletionTest):

    def setUp(self):
        super().setUp()
        self.material = Material.objects.create(
            name='Bola', icon='@', total_quantity=10, available_quantity=10,
        )

    def test_pending_materials_auto_returned(self):
        now = timezone.now()
        r = Reservation.objects.create(
            user=self.teacher, venue=self.venue,
            reservation_date=now.date(),
            start_time=(now - timedelta(minutes=90)).time(),
            end_time=(now - timedelta(minutes=30)).time(),
            status=Reservation.StatusChoices.ONGOING,
        )
        ReservationMaterial.objects.create(
            reservation=r, material=self.material, quantity=3,
        )
        self.material.available_quantity = 7
        self.material.save()

        result = complete_finished_reservations()
        self.assertEqual(result['materials_returned'], 1)
        self.material.refresh_from_db()
        self.assertEqual(self.material.available_quantity, 10)

    def test_return_status_set_to_auto(self):
        now = timezone.now()
        r = Reservation.objects.create(
            user=self.teacher, venue=self.venue,
            reservation_date=now.date(),
            start_time=(now - timedelta(minutes=90)).time(),
            end_time=(now - timedelta(minutes=30)).time(),
            status=Reservation.StatusChoices.ONGOING,
        )
        rm = ReservationMaterial.objects.create(
            reservation=r, material=self.material, quantity=2,
        )
        complete_finished_reservations()
        rm.refresh_from_db()
        self.assertEqual(rm.return_status, ReservationMaterial.ReturnStatus.AUTO)
        self.assertIsNotNone(rm.returned_at)

    def test_already_confirmed_materials_not_returned_again(self):
        """Material já devolvido antecipadamente não deve ser retornado 2x."""
        now = timezone.now()
        r = Reservation.objects.create(
            user=self.teacher, venue=self.venue,
            reservation_date=now.date(),
            start_time=(now - timedelta(minutes=90)).time(),
            end_time=(now - timedelta(minutes=30)).time(),
            status=Reservation.StatusChoices.ONGOING,
        )
        ReservationMaterial.objects.create(
            reservation=r, material=self.material, quantity=2,
            return_status=ReservationMaterial.ReturnStatus.CONFIRMED,
            returned_at=now,
        )
        self.material.available_quantity = 10  # já devolvido antes
        self.material.save()

        result = complete_finished_reservations()
        self.assertEqual(result['materials_returned'], 0)
        self.material.refresh_from_db()
        self.assertEqual(self.material.available_quantity, 10)

    def test_lost_materials_not_returned(self):
        now = timezone.now()
        r = Reservation.objects.create(
            user=self.teacher, venue=self.venue,
            reservation_date=now.date(),
            start_time=(now - timedelta(minutes=90)).time(),
            end_time=(now - timedelta(minutes=30)).time(),
            status=Reservation.StatusChoices.ONGOING,
        )
        ReservationMaterial.objects.create(
            reservation=r, material=self.material, quantity=1,
            return_status=ReservationMaterial.ReturnStatus.LOST,
        )
        result = complete_finished_reservations()
        self.assertEqual(result['materials_returned'], 0)
