from datetime import time, timedelta

from django.utils import timezone
from rest_framework import status

from apps.materials.models import Material
from apps.notices.models import Notice, NoticeDuration, NoticeType
from apps.reservations.models import Reservation, ReservationMaterial
from apps.venues.tests.views.test_venue_crud import VenueBaseTestCase


class StatusCascadeTests(VenueBaseTestCase):

    def setUp(self):
        super().setUp()
        self.venue = self._venue()
        self.future_date = timezone.now().date() + timedelta(days=5)

    def _make_future_reservation(self, user, days_ahead=5, hours=(14, 15)):
        return Reservation.objects.create(
            user=user,
            venue=self.venue,
            reservation_date=timezone.now().date() + timedelta(days=days_ahead),
            start_time=time(hours[0], 0),
            end_time=time(hours[1], 0),
        )

    def test_status_to_maintenance_cancels_future_reservations(self):
        r1 = self._make_future_reservation(self.teacher)
        r2 = self._make_future_reservation(self.support, days_ahead=6)

        self._authenticate(self.admin)
        response = self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        r1.refresh_from_db()
        r2.refresh_from_db()
        self.assertEqual(r1.status, Reservation.StatusChoices.CANCELED)
        self.assertEqual(r1.cancel_reason, 'VENUE_STATUS_CHANGED')
        self.assertEqual(r2.status, Reservation.StatusChoices.CANCELED)

    def test_status_to_blocked_cancels_future_reservations(self):
        r = self._make_future_reservation(self.teacher)
        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_bl.id)},
        )
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.StatusChoices.CANCELED)

    def test_status_to_operational_does_not_cancel(self):
        r = self._make_future_reservation(self.teacher)
        # venue já começa OPERATIONAL; mas se estivesse em MAINTENANCE
        # e voltasse para OPERATIONAL, não haveria cascade
        self.venue.venue_status = self.status_mt
        self.venue.save()

        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_op.id)},
        )
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.StatusChoices.SCHEDULED)

    def test_materials_returned(self):
        material = Material.objects.create(
            name='Bola', icon='@', total_quantity=10, available_quantity=7,
        )
        r = self._make_future_reservation(self.teacher)
        ReservationMaterial.objects.create(
            reservation=r, material=material, quantity=3,
        )

        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        material.refresh_from_db()
        self.assertEqual(material.available_quantity, 10)

    def test_ongoing_reservation_not_cancelled(self):
        """CA-VEN-04: reserva ONGOING não é cancelada."""
        now = timezone.now()
        ongoing = Reservation.objects.create(
            user=self.teacher, venue=self.venue,
            reservation_date=now.date(),
            start_time=(now - timedelta(minutes=30)).time(),
            end_time=(now + timedelta(minutes=30)).time(),
            status=Reservation.StatusChoices.ONGOING,
        )

        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        ongoing.refresh_from_db()
        self.assertEqual(ongoing.status, Reservation.StatusChoices.ONGOING)

    def test_past_reservations_not_touched(self):
        past = Reservation.objects.create(
            user=self.teacher, venue=self.venue,
            reservation_date=timezone.now().date() - timedelta(days=1),
            start_time=time(14, 0), end_time=time(15, 0),
            status=Reservation.StatusChoices.DONE,
        )

        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        past.refresh_from_db()
        self.assertEqual(past.status, Reservation.StatusChoices.DONE)

    def test_creates_maintenance_notice(self):
        self._make_future_reservation(self.teacher)
        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        notice = Notice.objects.filter(venue=self.venue).first()
        self.assertIsNotNone(notice)
        self.assertTrue(notice.is_active)
        self.assertIn('manutenção', notice.title.lower())
        self.assertIn(self.venue.name, notice.title)
        self.assertEqual(notice.author, self.admin)

    def test_auto_creates_notice_type_and_duration(self):
        """Se NoticeType/Duration não existirem, cascade cria com defaults."""
        self.assertEqual(NoticeType.objects.count(), 0)
        self.assertEqual(NoticeDuration.objects.count(), 0)

        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        self.assertEqual(NoticeType.objects.count(), 1)
        self.assertEqual(NoticeDuration.objects.count(), 1)

    def test_uses_existing_notice_type_when_present(self):
        existing_type = NoticeType.objects.create(name='Manutenção')
        existing_duration = NoticeDuration.objects.create(
            name='1 dia', duration_hours=48,
        )

        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        notice = Notice.objects.filter(venue=self.venue).first()
        self.assertEqual(notice.type, existing_type)
        self.assertEqual(notice.duration, existing_duration)

    def test_support_can_trigger_cascade(self):
        r = self._make_future_reservation(self.teacher)
        self._authenticate(self.support)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        r.refresh_from_db()
        self.assertEqual(r.status, Reservation.StatusChoices.CANCELED)

    def test_logs_cascade_with_metadata(self):
        self._make_future_reservation(self.teacher)
        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        from apps.activity_logs.models import ActivityLog
        log = ActivityLog.objects.filter(
            entity_type=ActivityLog.EntityChoices.VENUE,
            entity_id=self.venue.id,
            action_type=ActivityLog.ActionChoices.UPDATE,
        ).first()
        self.assertIsNotNone(log)
        self.assertIn('cancelled_reservations', log.metadata)
        self.assertEqual(log.metadata['old_status'], 'OPERATIONAL')
        self.assertEqual(log.metadata['new_status'], 'MAINTENANCE')
