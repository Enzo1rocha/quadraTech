from datetime import time, timedelta

from django.core import mail
from django.utils import timezone

from apps.notifications.models import NotificationLog
from apps.reservations.models import Reservation
from apps.venues.tests.views.test_venue_crud import VenueBaseTestCase


class MaintenanceNotificationTests(VenueBaseTestCase):

    def setUp(self):
        super().setUp()
        mail.outbox = []
        self.venue = self._venue()

    def _make_future_reservation(self, user, days_ahead=5, hours=(14, 15)):
        return Reservation.objects.create(
            user=user,
            venue=self.venue,
            reservation_date=timezone.now().date() + timedelta(days=days_ahead),
            start_time=time(hours[0], 0),
            end_time=time(hours[1], 0),
        )

    def test_email_sent_to_affected_teacher(self):
        self._make_future_reservation(self.teacher)

        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.teacher.email])

    def test_one_email_per_teacher_not_per_reservation(self):
        """Múltiplas reservas do mesmo teacher → 1 email."""
        self._make_future_reservation(self.teacher, days_ahead=5)
        self._make_future_reservation(self.teacher, days_ahead=7)

        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        self.assertEqual(len(mail.outbox), 1)

    def test_multiple_teachers_get_separate_emails(self):
        self._make_future_reservation(self.teacher)
        self._make_future_reservation(self.support)

        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        self.assertEqual(len(mail.outbox), 2)
        recipients = {m.to[0] for m in mail.outbox}
        self.assertEqual(recipients, {self.teacher.email, self.support.email})

    def test_no_email_when_no_reservations(self):
        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        self.assertEqual(len(mail.outbox), 0)

    def test_email_uses_maintenance_template(self):
        self._make_future_reservation(self.teacher)
        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        log = NotificationLog.objects.filter(
            recipient=self.teacher.email,
            status='SENT',
        ).first()
        self.assertIsNotNone(log)
        self.assertEqual(log.template, 'maintenance')

    def test_email_mentions_venue(self):
        self._make_future_reservation(self.teacher)
        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        html = mail.outbox[0].alternatives[0][0]
        self.assertIn(self.venue.name, html)

    def test_email_mentions_reservation_count(self):
        self._make_future_reservation(self.teacher, days_ahead=5)
        self._make_future_reservation(self.teacher, days_ahead=7)
        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        html = mail.outbox[0].alternatives[0][0]
        self.assertIn('2', html)

    def test_email_mentions_blocked_when_blocked_status(self):
        self._make_future_reservation(self.teacher)
        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_bl.id)},
        )
        html = mail.outbox[0].alternatives[0][0]
        self.assertIn('bloqueado', html.lower())

    def test_notification_log_records_sent_status(self):
        self._make_future_reservation(self.teacher)
        self._authenticate(self.admin)
        self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        self.assertTrue(
            NotificationLog.objects.filter(
                recipient=self.teacher.email,
                template='maintenance',
                status=NotificationLog.Status.SENT,
            ).exists()
        )
