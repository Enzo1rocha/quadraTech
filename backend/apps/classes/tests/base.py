from datetime import time

from apps.classes.models import Class, ClassShift
from apps.users.tests.base import AuthBaseTestCase


class ClassesBaseTestCase(AuthBaseTestCase):
    """Base com shifts + helpers para criar Class."""

    def setUp(self):
        super().setUp()
        self.shift_morning = ClassShift.objects.create(name='MORNING')
        self.shift_afternoon = ClassShift.objects.create(name='AFTERNOON')
        self.shift_evening = ClassShift.objects.create(name='EVENING')
        self.shift_integral = ClassShift.objects.create(name='INTEGRAL')

    def _class(self, **overrides):
        defaults = {
            'acronym_and_year': 'FUT-2026',
            'course_name': 'Futsal',
            'number_of_students': 20,
            'shift': self.shift_morning,
            'class_days': ['MON', 'WED'],
            'start_time': time(10, 0),
            'end_time': time(11, 0),
        }
        defaults.update(overrides)
        return Class.objects.create(**defaults)

    def _class_payload(self, **overrides):
        data = {
            'acronym_and_year': 'FUT-2026',
            'course_name': 'Futsal',
            'number_of_students': 20,
            'shift': str(self.shift_morning.id),
            'class_days': ['MON', 'WED'],
            'start_time': '10:00:00',
            'end_time': '11:00:00',
        }
        data.update(overrides)
        return data
