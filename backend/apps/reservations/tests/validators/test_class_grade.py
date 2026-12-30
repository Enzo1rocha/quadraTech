from datetime import date, time
from django.test import TestCase
from rest_framework.exceptions import ValidationError

from apps.classes.models import Class, ClassShift
from apps.reservations.validators import validate_class_grade_compliance


class ClassGradeComplianceTests(TestCase):

    def setUp(self):
        self.shift = ClassShift.objects.create(name='MORNING')
        self.class_obj = Class.objects.create(
            acronym_and_year='FUT-2026',
            course_name='Futsal',
            number_of_students=20,
            shift=self.shift,
            class_days=['MON', 'WED'],
            start_time=time(10, 0),
            end_time=time(11, 0),
        )

    def test_avulsa_passes(self):
        """class_obj=None → avulsa, sem grade para validar."""
        validate_class_grade_compliance(
            None, date(2026, 12, 24), time(8, 0), time(9, 0),
        )

    def test_is_extra_allows_outside_grade(self):
        """is_extra=True → permite qualquer dia/horário."""
        validate_class_grade_compliance(
            self.class_obj,
            date(2026, 12, 24),  # quinta, não é MON/WED
            time(8, 0), time(9, 0),
            is_extra=True,
        )

    def test_grade_match_passes(self):
        """Bate dia (MON) + horário exato → OK."""
        # 2026-12-21 é segunda
        validate_class_grade_compliance(
            self.class_obj, date(2026, 12, 21), time(10, 0), time(11, 0),
        )

    def test_wrong_day_raises(self):
        """2026-12-22 é terça, não está na grade."""
        with self.assertRaises(ValidationError) as ctx:
            validate_class_grade_compliance(
                self.class_obj, date(2026, 12, 22), time(10, 0), time(11, 0),
            )
        self.assertIn('dia', str(ctx.exception).lower())

    def test_wrong_time_raises(self):
        """Segunda, mas horário diferente do da turma."""
        with self.assertRaises(ValidationError) as ctx:
            validate_class_grade_compliance(
                self.class_obj, date(2026, 12, 21), time(14, 0), time(15, 0),
            )
        self.assertIn('horário', str(ctx.exception).lower())

    def test_partial_time_match_raises(self):
        """Só start_time igual não basta — precisa dos dois."""
        with self.assertRaises(ValidationError):
            validate_class_grade_compliance(
                self.class_obj,
                date(2026, 12, 21),
                time(10, 0),
                time(11, 30),  # end_time diferente
            )

    def test_extra_whitespace_does_not_affect(self):
        """is_extra=True ignorando a validação de grade."""
        validate_class_grade_compliance(
            self.class_obj,
            date(2026, 12, 22),  # terça
            time(8, 0), time(9, 0),
            is_extra=True,
        )
