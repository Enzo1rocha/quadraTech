from datetime import time

from django.test import TestCase

from apps.classes.api.serializers import (
    ClassSerializer,
    ClassShiftSerializer,
)
from apps.classes.models import Class, ClassShift


class ClassSerializerTests(TestCase):

    def setUp(self):
        self.shift = ClassShift.objects.create(name='MORNING')

    def _valid_data(self, **overrides):
        data = {
            'acronym_and_year': 'FUT-2026',
            'course_name': 'Futsal',
            'number_of_students': 20,
            'shift': str(self.shift.id),
            'class_days': ['MON', 'WED'],
            'start_time': '10:00:00',
            'end_time': '11:00:00',
        }
        data.update(overrides)
        return data

    def test_valid_data_passes(self):
        s = ClassSerializer(data=self._valid_data())
        self.assertTrue(s.is_valid(), s.errors)

    def test_start_after_end_fails(self):
        s = ClassSerializer(data=self._valid_data(
            start_time='11:00:00', end_time='10:00:00',
        ))
        self.assertFalse(s.is_valid())
        self.assertIn('end_time', s.errors)

    def test_start_equals_end_fails(self):
        s = ClassSerializer(data=self._valid_data(
            start_time='10:00:00', end_time='10:00:00',
        ))
        self.assertFalse(s.is_valid())
        self.assertIn('end_time', s.errors)

    def test_empty_class_days_fails(self):
        s = ClassSerializer(data=self._valid_data(class_days=[]))
        self.assertFalse(s.is_valid())
        self.assertIn('class_days', s.errors)

    def test_zero_students_fails(self):
        s = ClassSerializer(data=self._valid_data(number_of_students=0))
        self.assertFalse(s.is_valid())
        self.assertIn('number_of_students', s.errors)

    def test_negative_students_fails(self):
        s = ClassSerializer(data=self._valid_data(number_of_students=-5))
        self.assertFalse(s.is_valid())
        self.assertIn('number_of_students', s.errors)

    def test_shift_optional(self):
        s = ClassSerializer(data=self._valid_data(shift=None))
        self.assertTrue(s.is_valid(), s.errors)

    def test_duplicate_schedule_fails(self):
        Class.objects.create(
            acronym_and_year='A-2026',
            course_name='Futsal',
            number_of_students=20,
            shift=self.shift,
            class_days=['MON'],
            start_time=time(10, 0),
            end_time=time(11, 0),
        )
        s = ClassSerializer(data=self._valid_data(
            class_days=['MON'],
        ))
        self.assertFalse(s.is_valid())

    def test_same_time_different_days_ok(self):
        Class.objects.create(
            acronym_and_year='A-2026',
            course_name='Futsal',
            number_of_students=20,
            shift=self.shift,
            class_days=['MON'],
            start_time=time(10, 0),
            end_time=time(11, 0),
        )
        s = ClassSerializer(data=self._valid_data(
            class_days=['TUE'],
        ))
        self.assertTrue(s.is_valid(), s.errors)


class ClassShiftSerializerTests(TestCase):

    def test_valid_shift_passes(self):
        s = ClassShiftSerializer(data={'name': 'MORNING'})
        self.assertTrue(s.is_valid(), s.errors)

    def test_invalid_shift_fails(self):
        s = ClassShiftSerializer(data={'name': 'INVALIDO'})
        self.assertFalse(s.is_valid())

    def test_duplicate_name_fails(self):
        ClassShift.objects.create(name='MORNING')
        s = ClassShiftSerializer(data={'name': 'MORNING'})
        self.assertFalse(s.is_valid())
        self.assertIn('name', s.errors)
