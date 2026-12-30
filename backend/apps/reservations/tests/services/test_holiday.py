from datetime import date, time
from unittest.mock import patch

from django.test import TestCase
from rest_framework.exceptions import APIException, ValidationError

from apps.classes.models import Class, ClassShift
from apps.reservations.services import create_reservation
from apps.users.models import User
from apps.venues.models import Venue, VenueStatus, VenueType


HOLIDAY_MOCK = [{'date': '2026-12-25', 'name': 'Natal'}]


class BaseHolidayTest(TestCase):

    def setUp(self):
        self.shift = ClassShift.objects.create(name='MORNING')
        self.teacher = User.objects.create_user(
            email='t@t.com', password='x', name='T', role='TEACHER',
            position='P', telephone='1',
        )
        self.admin = User.objects.create_user(
            email='a@t.com', password='x', name='A', role='ADMIN',
            position='P', telephone='2',
        )
        self.director = User.objects.create_user(
            email='d@t.com', password='x', name='D', role='DIRECTOR',
            position='P', telephone='3',
        )
        self.support = User.objects.create_user(
            email='s@t.com', password='x', name='S', role='SUPPORT',
            position='P', telephone='4',
        )
        vt = VenueType.objects.create(name='Q')
        vs = VenueStatus.objects.create(name=VenueStatus.OPERATIONAL)
        self.venue = Venue.objects.create(
            name='V1', icon='@', venue_type=vt, venue_status=vs,
        )
        self.class_obj = Class.objects.create(
            acronym_and_year='FUT-2026', course_name='Futsal',
            number_of_students=20, shift=self.shift, class_days=['FRI'],
            start_time=time(10, 0), end_time=time(11, 0),
        )

    def _data(self, **overrides):
        data = {
            'user': self.teacher,
            'venue': self.venue,
            'class_obj': self.class_obj,
            'reservation_date': date(2026, 12, 25),  # Natal
            'start_time': time(10, 0),
            'end_time': time(11, 0),
            'is_extra': False,
            'justification': '',
            'holiday_override': False,
        }
        data.update(overrides)
        return data


class HolidayWithoutOverrideTests(BaseHolidayTest):

    @patch('apps.reservations.validators.get_holidays', return_value=HOLIDAY_MOCK)
    def test_teacher_gets_409_with_can_override_false(self, _):
        with self.assertRaises(APIException) as ctx:
            create_reservation(self._data(), user=self.teacher)
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertEqual(ctx.exception.detail['code'], 'HOLIDAY_CONFLICT')
        self.assertEqual(str(ctx.exception.detail["can_override"]), "False")

    @patch('apps.reservations.validators.get_holidays', return_value=HOLIDAY_MOCK)
    def test_admin_gets_409_with_can_override_true(self, _):
        with self.assertRaises(APIException) as ctx:
            create_reservation(self._data(user=self.admin), user=self.admin)
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertTrue(ctx.exception.detail['can_override'])

    @patch('apps.reservations.validators.get_holidays', return_value=HOLIDAY_MOCK)
    def test_director_gets_409_with_can_override_true(self, _):
        with self.assertRaises(APIException) as ctx:
            create_reservation(self._data(user=self.director), user=self.director)
        self.assertTrue(ctx.exception.detail['can_override'])

    @patch('apps.reservations.validators.get_holidays', return_value=HOLIDAY_MOCK)
    def test_support_gets_409_with_can_override_true(self, _):
        with self.assertRaises(APIException) as ctx:
            create_reservation(self._data(user=self.support), user=self.support)
        self.assertTrue(ctx.exception.detail['can_override'])


class HolidayWithOverrideTests(BaseHolidayTest):

    @patch('apps.reservations.validators.get_holidays', return_value=HOLIDAY_MOCK)
    def test_admin_can_override(self, _):
        reservation = create_reservation(
            self._data(holiday_override=True, user=self.admin),
            user=self.admin,
        )
        self.assertTrue(reservation.holiday_override)

    @patch('apps.reservations.validators.get_holidays', return_value=HOLIDAY_MOCK)
    def test_teacher_cannot_override(self, _):
        with self.assertRaises(ValidationError) as ctx:
            create_reservation(
                self._data(holiday_override=True, user=self.teacher),
                user=self.teacher,
            )
        self.assertIn('permiss', str(ctx.exception).lower())

    @patch('apps.reservations.validators.get_holidays', return_value=HOLIDAY_MOCK)
    def test_director_can_override(self, _):
        r = create_reservation(
            self._data(holiday_override=True, user=self.director),
            user=self.director,
        )
        self.assertTrue(r.holiday_override)

    @patch('apps.reservations.validators.get_holidays', return_value=HOLIDAY_MOCK)
    def test_support_can_override(self, _):
        r = create_reservation(
            self._data(holiday_override=True, user=self.support),
            user=self.support,
        )
        self.assertTrue(r.holiday_override)


class NonHolidayTests(BaseHolidayTest):

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_normal_date_no_holiday(self, _):
        r = create_reservation(self._data(), user=self.teacher)
        self.assertFalse(r.holiday_override)
