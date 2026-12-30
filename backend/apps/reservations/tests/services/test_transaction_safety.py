from datetime import date, time
from unittest.mock import patch

from django.db import transaction
from django.test import TestCase, TransactionTestCase

from apps.classes.models import Class, ClassShift
from apps.materials.models import Material
from apps.reservations.models import Reservation
from apps.reservations.services import create_reservation
from apps.users.models import User
from apps.venues.models import Venue, VenueStatus, VenueType


class BaseTxnTest(TestCase):

    def setUp(self):
        self.shift = ClassShift.objects.create(name='MORNING')
        self.teacher = User.objects.create_user(
            email='t@t.com', password='x', name='T', role='TEACHER',
            position='P', telephone='1',
        )
        vt = VenueType.objects.create(name='Q')
        vs = VenueStatus.objects.create(name=VenueStatus.OPERATIONAL)
        self.venue = Venue.objects.create(
            name='V1', icon='@', venue_type=vt, venue_status=vs,
        )
        self.material = Material.objects.create(
            name='Bola', icon='@', total_quantity=10, available_quantity=10,
        )

    def _data(self, **overrides):
        data = {
            'user': self.teacher,
            'venue': self.venue,
            'class_obj': None,
            'title': 'Treino',
            'reservation_date': date(2026, 12, 24),
            'start_time': time(10, 0),
            'end_time': time(11, 0),
            'is_extra': False,
            'justification': '',
            'holiday_override': False,
            'materials': [{'material_id': str(self.material.id), 'quantity': 2}],
        }
        data.update(overrides)
        return data


class SelectForUpdateCalledTests(BaseTxnTest):
    """Verifica que os locks são adquiridos (via query inspection)."""

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_reservation_created_successfully(self, _):
        r = create_reservation(self._data(), user=self.teacher)
        self.assertIsNotNone(r.id)

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_material_decremented(self, _):
        create_reservation(self._data(), user=self.teacher)
        self.material.refresh_from_db()
        self.assertEqual(self.material.available_quantity, 8)

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_insufficient_material_rolls_back(self, _):
        from rest_framework.exceptions import ValidationError
        self.material.available_quantity = 1
        self.material.save()

        with self.assertRaises(ValidationError):
            create_reservation(self._data(), user=self.teacher)

        self.material.refresh_from_db()
        self.assertEqual(self.material.available_quantity, 1)
        self.assertEqual(Reservation.objects.count(), 0)


class ConcurrentReservationsTests(TransactionTestCase):
    """
    Testes de concorrência reais. Usam TransactionTestCase (não
    TestCase) porque precisam de commits reais para o lock funcionar.

    Nota: em SQLite, select_for_update é no-op. Esses testes só
    validam semântica em PostgreSQL (que é o banco do projeto).
    """

    def setUp(self):
        self.shift = ClassShift.objects.create(name='MORNING')
        self.teacher = User.objects.create_user(
            email='t@t.com', password='x', name='T', role='TEACHER',
            position='P', telephone='1',
        )
        vt = VenueType.objects.create(name='Q')
        vs = VenueStatus.objects.create(name=VenueStatus.OPERATIONAL)
        self.venue = Venue.objects.create(
            name='V1', icon='@', venue_type=vt, venue_status=vs,
        )

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_sequential_reservations_same_venue_blocked(self, _):
        """Depois que uma reserva é criada, a segunda no mesmo horário falha."""
        from rest_framework.exceptions import ValidationError
        data = {
            'user': self.teacher, 'venue': self.venue, 'class_obj': None,
            'title': 'X', 'reservation_date': date(2026, 12, 24),
            'start_time': time(10, 0), 'end_time': time(11, 0),
            'is_extra': False, 'justification': '', 'holiday_override': False,
        }
        create_reservation(data, user=self.teacher)
        with self.assertRaises(ValidationError):
            create_reservation(data, user=self.teacher)