from datetime import time

from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.classes.models import Class, ClassShift


class ClassTimeConstraintTests(TestCase):

    def setUp(self):
        self.shift = ClassShift.objects.create(name='MORNING')

    def _payload(self, **overrides):
        defaults = {
            'acronym_and_year': 'X-2026',
            'course_name': 'X',
            'number_of_students': 10,
            'shift': self.shift,
            'class_days': ['MON'],
            'start_time': time(10, 0),
            'end_time': time(11, 0),
        }
        defaults.update(overrides)
        return defaults

    def test_start_before_end_passes(self):
        c = Class.objects.create(**self._payload(
            start_time=time(10, 0), end_time=time(11, 0),
        ))
        self.assertIsNotNone(c.id)

    def test_start_equals_end_fails(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Class.objects.create(**self._payload(
                    start_time=time(10, 0), end_time=time(10, 0),
                ))

    def test_start_after_end_fails(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Class.objects.create(**self._payload(
                    start_time=time(11, 0), end_time=time(10, 0),
                ))
