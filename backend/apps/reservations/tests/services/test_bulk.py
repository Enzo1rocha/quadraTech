from datetime import date, time
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.classes.models import Class, ClassShift
from apps.reservations.models import Reservation
from apps.reservations.services import bulk_create_reservations
from apps.users.models import User
from apps.venues.models import Venue, VenueStatus, VenueType


class BaseBulkTest(TestCase):

    def setUp(self):
        self.teacher = User.objects.create_user(
            email='t@t.com', password='x', name='T', role='TEACHER',
            position='P', telephone='1',
        )
        self.admin = User.objects.create_user(
            email='a@t.com', password='x', name='A', role='ADMIN',
            position='P', telephone='2',
        )
        self.shift = ClassShift.objects.create(name='MORNING')
        self.class_obj = Class.objects.create(
            acronym_and_year='FUT-2026', course_name='Futsal',
            number_of_students=20, shift=self.shift,
            class_days=['MON', 'WED'],
            start_time=time(10, 0), end_time=time(11, 0),
        )
        vt = VenueType.objects.create(name='Q')
        vs = VenueStatus.objects.create(name=VenueStatus.OPERATIONAL)
        self.venue = Venue.objects.create(
            name='V1', icon='@', venue_type=vt, venue_status=vs,
        )

    def _run_bulk(self, start_date, end_date, target_user=None):
        return bulk_create_reservations(
            class_obj=self.class_obj,
            venue=self.venue,
            start_date=start_date,
            end_date=end_date,
            acting_user=self.teacher,
            target_user=target_user or self.teacher,
        )


class BulkHappyPathTests(BaseBulkTest):

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_creates_only_matching_days(self, _):
        # 2026-12-21 é segunda, 23 é quarta, 25 é sexta
        start = date(2026, 12, 21)
        end = date(2026, 12, 27)
        result = self._run_bulk(start, end)
        self.assertEqual(len(result['created']), 2)  # MON + WED
        self.assertEqual(result['summary']['matching_days'], 2)

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_all_share_recurrence_group(self, _):
        result = self._run_bulk(date(2026, 12, 21), date(2026, 12, 27))
        group = result['recurrence_group']
        reservations = Reservation.objects.filter(recurrence_group=group)
        self.assertEqual(reservations.count(), 2)
        for r in reservations:
            self.assertTrue(r.is_recurring)

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_returns_summary(self, _):
        result = self._run_bulk(date(2026, 12, 21), date(2026, 12, 27))
        self.assertEqual(result['summary']['total_days'], 7)
        self.assertEqual(result['summary']['matching_days'], 2)
        self.assertEqual(result['summary']['created'], 2)
        self.assertEqual(result['summary']['skipped'], 0)

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_holidays_are_skipped(self, _):
        with patch(
            'apps.reservations.validators.get_holidays',
            return_value=[{'date': '2026-12-23', 'name': 'Natal Antecipado'}],
        ):
            result = self._run_bulk(date(2026, 12, 21), date(2026, 12, 27))
        self.assertEqual(len(result['created']), 1)  # só MON
        self.assertEqual(len(result['skipped']), 1)
        self.assertEqual(result['skipped'][0]['code'], 'HOLIDAY')
        self.assertIn('Natal Antecipado', result['skipped'][0]['reason'])

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_conflicts_are_skipped(self, _):
        # Reserva já ocupando o primeiro horário (2026-12-21 MON 10-11)
        Reservation.objects.create(
            user=self.teacher, venue=self.venue, class_obj=None,
            title='Ocupado',
            reservation_date=date(2026, 12, 21),
            start_time=time(10, 0), end_time=time(11, 0),
        )
        result = self._run_bulk(date(2026, 12, 21), date(2026, 12, 27))
        self.assertEqual(len(result['created']), 1)  # só WED
        self.assertEqual(len(result['skipped']), 1)
        self.assertEqual(result['skipped'][0]['code'], 'CONFLICT')

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_empty_range_returns_empty(self, _):
        result = self._run_bulk(date(2026, 12, 22), date(2026, 12, 22))  # terça
        self.assertEqual(len(result['created']), 0)
        self.assertEqual(result['summary']['matching_days'], 0)


class BulkValidationTests(BaseBulkTest):

    def test_start_after_end_raises(self):
        with self.assertRaises(ValidationError):
            self._run_bulk(date(2026, 12, 27), date(2026, 12, 21))

    def test_inactive_user_raises(self):
        self.teacher.is_active = False
        self.teacher.save()
        with self.assertRaises(ValidationError):
            self._run_bulk(date(2026, 12, 21), date(2026, 12, 27))


class BulkCreatesForTargetUserTests(BaseBulkTest):

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_admin_creates_for_teacher(self, _):
        result = bulk_create_reservations(
            class_obj=self.class_obj,
            venue=self.venue,
            start_date=date(2026, 12, 21),
            end_date=date(2026, 12, 27),
            acting_user=self.admin,
            target_user=self.teacher,
        )
        reservations = Reservation.objects.filter(
            recurrence_group=result['recurrence_group']
        )
        for r in reservations:
            self.assertEqual(r.user, self.teacher)