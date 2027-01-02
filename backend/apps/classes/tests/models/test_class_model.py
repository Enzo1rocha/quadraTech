from datetime import time

from django.test import TestCase

from apps.classes.models import Class, ClassShift


class ClassModelTests(TestCase):

    def setUp(self):
        self.shift = ClassShift.objects.create(name='MORNING')

    def _class(self, **overrides):
        defaults = {
            'acronym_and_year': 'FUT-2026',
            'course_name': 'Futsal',
            'number_of_students': 20,
            'shift': self.shift,
            'class_days': ['MON'],
            'start_time': time(10, 0),
            'end_time': time(11, 0),
        }
        defaults.update(overrides)
        return Class.objects.create(**defaults)

    def test_shift_is_optional(self):
        c = self._class(shift=None)
        self.assertIsNone(c.shift)

    def test_shift_can_be_set(self):
        c = self._class()
        self.assertEqual(c.shift, self.shift)

    def test_is_active_default_true(self):
        c = self._class()
        self.assertTrue(c.is_active)

    def test_str_with_shift(self):
        c = self._class()
        self.assertIn('FUT-2026', str(c))
        self.assertIn('Futsal', str(c))

    def test_shift_str(self):
        self.assertEqual(str(self.shift), 'MORNING')

    def test_class_days_accepts_multiple(self):
        c = self._class(class_days=['MON', 'WED', 'FRI'])
        self.assertEqual(c.class_days, ['MON', 'WED', 'FRI'])

    def test_shift_protect_from_delete_when_in_use(self):
        from django.db.models.deletion import ProtectedError
        self._class()
        with self.assertRaises(ProtectedError):
            self.shift.delete()

    def test_shift_can_be_deleted_when_unused(self):
        unused = ClassShift.objects.create(name='EVENING')
        unused.delete()
        self.assertFalse(ClassShift.objects.filter(name='EVENING').exists())
