from django.test import TestCase

from apps.reservations.models import Reservation, ReservationMaterial


class ReservationModelTests(TestCase):
    """Modelo Reservation — defaults dos campos SRS e properties."""

    def _make_reservation(self, **overrides):
        from apps.classes.models import Class, ClassShift
        from apps.users.models import User
        from apps.venues.models import Venue, VenueStatus, VenueType
        from datetime import date, time

        if 'user' not in overrides:
            overrides['user'] = User.objects.create_user(
                email='u@t.com', password='x', name='U',
                role='TEACHER', position='T', telephone='1',
            )
        if 'venue' not in overrides:
            vt = VenueType.objects.create(name='Q')
            vs = VenueStatus.objects.create(name=VenueStatus.OPERATIONAL)
            overrides['venue'] = Venue.objects.create(
                name='V1', icon='@', venue_type=vt, venue_status=vs,
            )
        defaults = {
            'reservation_date': date(2026, 12, 25),
            'start_time': time(10, 0),
            'end_time': time(11, 0),
        }
        defaults.update(overrides)
        return Reservation.objects.create(**defaults)

    def test_srs_defaults(self):
        r = self._make_reservation()
        self.assertFalse(r.is_extra)
        self.assertEqual(r.justification, '')
        self.assertFalse(r.is_recurring)
        self.assertIsNone(r.recurrence_group)
        self.assertFalse(r.holiday_override)
        self.assertEqual(r.cancel_reason, '')

    def test_class_obj_is_optional(self):
        r = self._make_reservation()
        self.assertIsNone(r.class_obj)

    def test_class_obj_can_be_set(self):
        from apps.classes.models import Class, ClassShift
        from datetime import time
        cs = ClassShift.objects.create(name='MORNING')
        c = Class.objects.create(
            acronym_and_year='FUT-2026', course_name='Futsal',
            number_of_students=20, shift=cs, class_days=['MON'],
            start_time=time(10, 0), end_time=time(11, 0),
        )
        r = self._make_reservation(class_obj=c)
        self.assertEqual(r.class_obj, c)

    def test_avulsa_with_title(self):
        r = self._make_reservation(title='Treino', class_obj=None)
        self.assertEqual(r.title, 'Treino')
        self.assertIsNone(r.class_obj)

    def test_str(self):
        r = self._make_reservation()
        self.assertIn('V1', str(r))
        self.assertIn('2026-12-25', str(r))


class ReservationMaterialModelTests(TestCase):

    def test_defaults(self):
        from apps.classes.models import Class, ClassShift
        from apps.materials.models import Material
        from apps.users.models import User
        from apps.venues.models import Venue, VenueStatus, VenueType
        from datetime import date, time

        user = User.objects.create_user(
            email='u@t.com', password='x', name='U',
            role='TEACHER', position='T', telephone='1',
        )
        vt = VenueType.objects.create(name='Q')
        vs = VenueStatus.objects.create(name=VenueStatus.OPERATIONAL)
        venue = Venue.objects.create(name='V1', icon='@', venue_type=vt, venue_status=vs)
        reservation = Reservation.objects.create(
            user=user, venue=venue,
            reservation_date=date(2026, 12, 25),
            start_time=time(10, 0), end_time=time(11, 0),
        )
        material = Material.objects.create(
            name='Bola', icon='@', total_quantity=10, available_quantity=10,
        )

        rm = ReservationMaterial.objects.create(
            reservation=reservation, material=material, quantity=2,
        )
        self.assertEqual(rm.return_status, ReservationMaterial.ReturnStatus.PENDING)
        self.assertIsNone(rm.returned_at)
        self.assertEqual(rm.return_notes, '')

    def test_return_status_choices(self):
        choices = dict(ReservationMaterial.ReturnStatus.choices)
        self.assertIn('PENDING', choices)
        self.assertIn('AUTO', choices)
        self.assertIn('CONFIRMED', choices)
        self.assertIn('LOST', choices)
        self.assertIn('DAMAGED', choices)