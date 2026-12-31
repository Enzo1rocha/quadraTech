from datetime import date, time
from unittest.mock import patch

from rest_framework import status

from apps.classes.models import Class, ClassShift
from apps.materials.models import Material
from apps.reservations.models import Reservation
from apps.users.models import User
from apps.users.tests.base import AuthBaseTestCase
from apps.venues.models import Venue, VenueStatus, VenueType


class ReservationsBaseTestCase(AuthBaseTestCase):
    """Base com venue, class e material prontos."""

    def setUp(self):
        super().setUp()
        # Venue operacional
        vt = VenueType.objects.create(name='Quadra Poliesportiva')
        vs = VenueStatus.objects.create(name=VenueStatus.OPERATIONAL)
        self.venue = Venue.objects.create(
            name='Quadra 1', icon='🏀', venue_type=vt, venue_status=vs,
        )

        # Class com grade MON/WED 10:00-11:00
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

        # Material com estoque
        self.material = Material.objects.create(
            name='Bola de Futsal', icon='⚽',
            total_quantity=10, available_quantity=10,
        )


class AvulsaReservationEndpointTests(ReservationsBaseTestCase):
    """
    Ref: RF-RES-09, RN-19, CA-RES-06, CA-RES-07.

    Reserva avulsa: class_obj nulo + title obrigatório.
    """

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_avulsa_with_title_creates(self, _):
        self._authenticate(self.teacher)
        response = self.client.post('/api/reservations/',
        {
            'user': str(self.teacher.id),
            'venue': str(self.venue.id),
            'class_obj': None,
            'title': 'Treino de Futsal',
            'reservation_date': '2026-12-24',  # quinta-feira
            'start_time': '14:00:00',
            'end_time': '15:00:00',
        }, 
        format='json'
        )
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED,
            getattr(response, 'data', None),
        )
        self.assertEqual(Reservation.objects.count(), 1)
        r = Reservation.objects.first()
        self.assertIsNone(r.class_obj)
        self.assertEqual(r.title, 'Treino de Futsal')

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_avulsa_without_title_returns_400(self, _):
        self._authenticate(self.teacher)
        response = self.client.post('/api/reservations/', 
        {
            'user': str(self.teacher.id),
            'venue': str(self.venue.id),
            'class_obj': None,
            'title': None,
            'reservation_date': '2026-12-24',
            'start_time': '14:00:00',
            'end_time': '15:00:00',
        },
        format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('title', response.data)

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_avulsa_with_material_decrements_quantity(self, _):
        self._authenticate(self.teacher)
        response = self.client.post('/api/reservations/',
        {
            'user': str(self.teacher.id),
            'venue': str(self.venue.id),
            'class_obj': None,
            'title': 'Treino com bola',
            'reservation_date': '2026-12-24',
            'start_time': '14:00:00',
            'end_time': '15:00:00',
            'materials': [{'material_id': str(self.material.id), 'quantity': 3}],
        },
        format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.material.refresh_from_db()
        self.assertEqual(self.material.available_quantity, 7)

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_avulsa_does_not_validate_class_grade(self, _):
        """Avulsa ignora grade da turma — não pode levantar erro de grade."""
        self._authenticate(self.teacher)
        response = self.client.post('/api/reservations/', 
        {
            'user': str(self.teacher.id),
            'venue': str(self.venue.id),
            'class_obj': None,
            'title': 'Treino em dia aleatório',
            'reservation_date': '2026-12-24',  # quinta (grade é MON/WED)
            'start_time': '14:00:00',
            'end_time': '15:00:00',
        },
        format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class ExcecaoReservationEndpointTests(ReservationsBaseTestCase):
    """
    Ref: RF-RES-10, RN-20, CA-RES-08.

    Reserva de exceção: is_extra=True + justification obrigatória,
    permite fora da grade da turma.
    """

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_excecao_creates_outside_grade(self, _):
        """Quinta-feira não está na grade (MON/WED) — mas is_extra permite."""
        self._authenticate(self.teacher)
        response = self.client.post('/api/reservations/', 
        {
            'user': str(self.teacher.id),
            'venue': str(self.venue.id),
            'class_obj': str(self.class_obj.id),
            'reservation_date': '2026-12-24',  # quinta
            'start_time': '14:00:00',
            'end_time': '15:00:00',
            'is_extra': True,
            'justification': 'Reposição de aula',
        },
        format='json',
        )
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED,
            getattr(response, 'data', None),
        )
        r = Reservation.objects.first()
        self.assertTrue(r.is_extra)
        self.assertEqual(r.justification, 'Reposição de aula')

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_excecao_without_justification_returns_400(self, _):
        self._authenticate(self.teacher)
        response = self.client.post('/api/reservations/',
        {
            'user': str(self.teacher.id),
            'venue': str(self.venue.id),
            'class_obj': str(self.class_obj.id),
            'reservation_date': '2026-12-24',
            'start_time': '14:00:00',
            'end_time': '15:00:00',
            'is_extra': True,
            'justification': '',
        },
        format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('justification', response.data)

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_excecao_without_class_obj_returns_400(self, _):
        self._authenticate(self.teacher)
        response = self.client.post('/api/reservations/', 
        {
            'user': str(self.teacher.id),
            'venue': str(self.venue.id),
            'class_obj': None,
            'title': 'X',
            'reservation_date': '2026-12-24',
            'start_time': '14:00:00',
            'end_time': '15:00:00',
            'is_extra': True,
            'justification': 'Motivo',
        },
        format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('is_extra', response.data)

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_regular_class_reservation_outside_grade_returns_400(self, _):
        """Sem is_extra, fora da grade → 400."""
        self._authenticate(self.teacher)
        response = self.client.post('/api/reservations/', 
        {
            'user': str(self.teacher.id),
            'venue': str(self.venue.id),
            'class_obj': str(self.class_obj.id),
            'reservation_date': '2026-12-24',  # quinta
            'start_time': '14:00:00',
            'end_time': '15:00:00',
        },
        format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch('apps.reservations.validators.get_holidays', return_value=[])
    def test_regular_class_reservation_on_grade_creates(self, _):
        """Bate grade (MON 10:00-11:00) → 201."""
        self._authenticate(self.teacher)
        # 2026-12-21 é segunda
        response = self.client.post('/api/reservations/', 
        {
            'user': str(self.teacher.id),
            'venue': str(self.venue.id),
            'class_obj': str(self.class_obj.id),
            'reservation_date': '2026-12-21',
            'start_time': '10:00:00',
            'end_time': '11:00:00',
        },
        format='json',
        )
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED,
            getattr(response, 'data', None),
        )