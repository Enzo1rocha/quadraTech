import uuid
from datetime import time
from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.classes.models import Class, ClassShift, WeekDay
from apps.reservations.api.serializers import ReservationCreateSerializer
from apps.venues.models import Venue, VenueStatus, VenueType

User = get_user_model()


class ReservationCreateSerializerTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email='professor@escola.com',
            name='Professor Teste',
            telephone='11999999999',
            position='Docente',
            password='password123',
        )

        venue_type = VenueType.objects.create(name='Quadra')
        venue_status = VenueStatus.objects.create(name=VenueStatus.OPERATIONAL)

        self.venue = Venue.objects.create(
            name='Quadra Poliesportiva',
            icon='🏀',
            venue_type=venue_type,
            venue_status=venue_status,
        )

        class_shift = ClassShift.objects.create(name=ClassShift.MORNING)

        self.class_obj = Class.objects.create(
            acronym_and_year='3A-2026',
            course_name='Ensino Médio',
            number_of_students=35,
            shift=class_shift,
            class_days=[WeekDay.MON, WeekDay.WED, WeekDay.FRI],
            start_time=time(7, 30),
            end_time=time(12, 0),
        )

    def _valid_data(self, **overrides):
        data = {
            'title': 'Aula',
            'user': str(self.user.id),
            'venue': str(self.venue.id),
            'class_obj': str(self.class_obj.id),
            'reservation_date': '2026-12-25',
            'start_time': '10:00:00',
            'end_time': '11:00:00',
        }
        data.update(overrides)
        return data

    def test_valid_data_passes(self):
        s = ReservationCreateSerializer(data=self._valid_data())
        self.assertTrue(s.is_valid(), s.errors)

    def test_end_time_before_start_time_fails(self):
        s = ReservationCreateSerializer(data=self._valid_data(
            start_time='11:00:00', end_time='10:00:00',
        ))
        self.assertFalse(s.is_valid())
        self.assertIn('end_time', s.errors)

    def test_end_time_equal_start_time_fails(self):
        s = ReservationCreateSerializer(data=self._valid_data(
            start_time='10:00:00', end_time='10:00:00',
        ))
        self.assertFalse(s.is_valid())
        self.assertIn('end_time', s.errors)

    def test_avulsa_requires_title(self):
        s = ReservationCreateSerializer(data=self._valid_data(
            class_obj=None, title=None,
        ))
        self.assertFalse(s.is_valid())
        self.assertIn('title', s.errors)

    def test_avulsa_with_title_is_valid(self):
        s = ReservationCreateSerializer(data=self._valid_data(
            class_obj=None, title='Treino',
        ))
        self.assertTrue(s.is_valid(), s.errors)

    def test_is_extra_requires_class_obj(self):
        s = ReservationCreateSerializer(data=self._valid_data(
            class_obj=None, title='X', is_extra=True, justification='motivo',
        ))
        self.assertFalse(s.is_valid())
        self.assertIn('is_extra', s.errors)

    def test_is_extra_requires_justification(self):
        s = ReservationCreateSerializer(data=self._valid_data(
            is_extra=True, justification='',
        ))
        self.assertFalse(s.is_valid())
        self.assertIn('justification', s.errors)

    def test_is_extra_whitespace_justification_fails(self):
        s = ReservationCreateSerializer(data=self._valid_data(
            is_extra=True, justification='   ',
        ))
        self.assertFalse(s.is_valid())
        self.assertIn('justification', s.errors)

    def test_is_extra_with_justification_is_valid(self):
        s = ReservationCreateSerializer(data=self._valid_data(
            is_extra=True, justification='Evento especial',
        ))
        self.assertTrue(s.is_valid(), s.errors)

    def test_materials_valid_passes(self):
        s = ReservationCreateSerializer(data=self._valid_data(
            materials=[{'material_id': str(uuid.uuid4()), 'quantity': 2}],
        ))
        self.assertTrue(s.is_valid(), s.errors)

    def test_materials_zero_quantity_fails(self):
        s = ReservationCreateSerializer(data=self._valid_data(
            materials=[{'material_id': str(uuid.uuid4()), 'quantity': 0}],
        ))
        self.assertFalse(s.is_valid())
        self.assertIn('materials', s.errors)
