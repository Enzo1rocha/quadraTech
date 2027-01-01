from rest_framework import status

from apps.users.tests.base import AuthBaseTestCase
from apps.venues.models import Venue, VenueStatus, VenueType


class VenueBaseTestCase(AuthBaseTestCase):

    def setUp(self):
        super().setUp()
        self.vt = VenueType.objects.create(name='Quadra Poliesportiva')
        self.status_op = VenueStatus.objects.create(name=VenueStatus.OPERATIONAL)
        self.status_mt = VenueStatus.objects.create(name=VenueStatus.MAINTENANCE)
        self.status_bl = VenueStatus.objects.create(name=VenueStatus.BLOCKED)

    def _venue(self, **overrides):
        defaults = {
            'name': 'Quadra 1',
            'icon': '🏀',
            'venue_type': self.vt,
            'venue_status': self.status_op,
        }
        defaults.update(overrides)
        return Venue.objects.create(**defaults)

    def _payload(self, **overrides):
        data = {
            'name': 'Nova Quadra',
            'description': 'Descrição',
            'icon': '⚽',
            'venue_type': str(self.vt.id),
            'venue_status': str(self.status_op.id),
        }
        data.update(overrides)
        return data


class VenueTypeCRUDTests(VenueBaseTestCase):

    def test_any_authenticated_can_list(self):
        self._authenticate(self.teacher)
        response = self.client.get('/api/venue-types/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_create(self):
        self._authenticate(self.admin)
        response = self.client.post('/api/venue-types/', {'name': 'Ginásio'})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_director_can_create(self):
        self._authenticate(self.director)
        response = self.client.post('/api/venue-types/', {'name': 'Campo'})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_teacher_cannot_create(self):
        self._authenticate(self.teacher)
        response = self.client.post('/api/venue-types/', {'name': 'X'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_create(self):
        self._authenticate(self.support)
        response = self.client.post('/api/venue-types/', {'name': 'X'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_duplicate_name_rejected(self):
        self._authenticate(self.admin)
        response = self.client.post(
            '/api/venue-types/', {'name': 'quadra poliesportiva'},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_teacher_cannot_update(self):
        self._authenticate(self.teacher)
        response = self.client.patch(
            f'/api/venue-types/{self.vt.id}/', {'name': 'X'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_delete(self):
        self._authenticate(self.admin)
        unused = VenueType.objects.create(name='Não usado')
        response = self.client.delete(f'/api/venue-types/{unused.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_cannot_delete_in_use_type(self):
        """PROTECT FK — tipo em uso não pode ser deletado."""
        self._venue()
        self._authenticate(self.admin)
        response = self.client.delete(f'/api/venue-types/{self.vt.id}/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class VenueStatusCRUDTests(VenueBaseTestCase):

    def test_any_authenticated_can_list(self):
        self._authenticate(self.teacher)
        response = self.client.get('/api/venue-statuses/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_create(self):
        self._authenticate(self.admin)
        response = self.client.post(
            '/api/venue-statuses/', {'name': 'BLOCKED'},
        )
        # BLOCKED já existe no setUp
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_name_rejected(self):
        self._authenticate(self.admin)
        response = self.client.post(
            '/api/venue-statuses/', {'name': 'INVALIDO'},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_teacher_cannot_create(self):
        self._authenticate(self.teacher)
        response = self.client.post(
            '/api/venue-statuses/', {'name': 'OPERATIONAL'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class VenueCRUDTests(VenueBaseTestCase):

    def test_any_authenticated_can_list(self):
        self._venue()
        self._authenticate(self.teacher)
        response = self.client.get('/api/venues/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_create(self):
        self._authenticate(self.admin)
        response = self.client.post('/api/venues/', self._payload())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Venue.objects.count(), 1)

    def test_director_can_create(self):
        self._authenticate(self.director)
        response = self.client.post('/api/venues/', self._payload())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_teacher_cannot_create(self):
        self._authenticate(self.teacher)
        response = self.client.post('/api/venues/', self._payload())
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_create(self):
        self._authenticate(self.support)
        response = self.client.post('/api/venues/', self._payload())
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_serializer_includes_type_and_status_names(self):
        self._authenticate(self.admin)
        response = self.client.post('/api/venues/', self._payload())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['venue_type_name'], 'Quadra Poliesportiva')
        self.assertEqual(response.data['venue_status_name'], 'OPERATIONAL')


class VenueUpdatePermissionsTests(VenueBaseTestCase):

    def setUp(self):
        super().setUp()
        self.venue = self._venue()

    def test_admin_can_update_any_field(self):
        self._authenticate(self.admin)
        response = self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'name': 'Renamed', 'icon': '⚽'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_director_can_update_any_field(self):
        self._authenticate(self.director)
        response = self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'name': 'Renamed'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_support_can_update_only_status(self):
        self._authenticate(self.support)
        response = self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_support_cannot_update_name(self):
        self._authenticate(self.support)
        response = self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'name': 'Hacked'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_update_status_and_name(self):
        """SUPPORT não pode fazer PATCH multi-field com campos não-status."""
        self._authenticate(self.support)
        response = self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {
                'venue_status': str(self.status_mt.id),
                'name': 'Hacked',
            },
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_teacher_cannot_update_anything(self):
        self._authenticate(self.teacher)
        response = self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'venue_status': str(self.status_mt.id)},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class VenueSoftDeleteTests(VenueBaseTestCase):

    def setUp(self):
        super().setUp()
        self.venue = self._venue()

    def test_admin_soft_deletes(self):
        self._authenticate(self.admin)
        response = self.client.delete(f'/api/venues/{self.venue.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.venue.refresh_from_db()
        self.assertFalse(self.venue.is_active)
        # Não foi excluído fisicamente
        self.assertTrue(Venue.objects.filter(id=self.venue.id).exists())

    def test_director_can_soft_delete(self):
        self._authenticate(self.director)
        response = self.client.delete(f'/api/venues/{self.venue.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_teacher_cannot_delete(self):
        self._authenticate(self.teacher)
        response = self.client.delete(f'/api/venues/{self.venue.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_delete(self):
        self._authenticate(self.support)
        response = self.client.delete(f'/api/venues/{self.venue.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_deleted_venue_hidden_from_default_list(self):
        self.venue.is_active = False
        self.venue.save()
        self._authenticate(self.teacher)
        response = self.client.get('/api/venues/')
        self.assertEqual(response.data['count'], 0)

    def test_deleted_venue_visible_with_is_active_false(self):
        self.venue.is_active = False
        self.venue.save()
        self._authenticate(self.teacher)
        response = self.client.get('/api/venues/?is_active=false')
        self.assertEqual(response.data['count'], 1)

    def test_is_active_all_shows_both(self):
        self._venue(name='Active Venue')
        self.venue.is_active = False
        self.venue.save()
        self._authenticate(self.teacher)
        response = self.client.get('/api/venues/?is_active=all')
        self.assertEqual(response.data['count'], 2)

    def test_reactivate_via_patch(self):
        self.venue.is_active = False
        self.venue.save()
        self._authenticate(self.admin)
        response = self.client.patch(
            f'/api/venues/{self.venue.id}/',
            {'is_active': True},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.venue.refresh_from_db()
        self.assertTrue(self.venue.is_active)


class VenueFilterTests(VenueBaseTestCase):

    def setUp(self):
        super().setUp()
        self.vt2 = VenueType.objects.create(name='Campo')
        self.v1 = self._venue(name='Quadra A', venue_status=self.status_op)
        self.v2 = self._venue(
            name='Quadra B', venue_type=self.vt2, venue_status=self.status_mt,
        )

    def test_filter_by_name_icontains(self):
        self._authenticate(self.admin)
        response = self.client.get('/api/venues/?name=quadra')
        self.assertEqual(response.data['count'], 2)

    def test_filter_by_name_exact_match_via_icontains(self):
        self._authenticate(self.admin)
        response = self.client.get('/api/venues/?name=quadra a')
        self.assertEqual(response.data['count'], 1)

    def test_filter_by_venue_type(self):
        self._authenticate(self.admin)
        response = self.client.get(f'/api/venues/?venue_type={self.vt2.id}')
        self.assertEqual(response.data['count'], 1)

    def test_filter_by_venue_status_id(self):
        self._authenticate(self.admin)
        response = self.client.get(
            f'/api/venues/?venue_status={self.status_op.id}'
        )
        self.assertEqual(response.data['count'], 1)

    def test_filter_by_venue_status_name(self):
        self._authenticate(self.admin)
        response = self.client.get('/api/venues/?venue_status_name=MAINTENANCE')
        self.assertEqual(response.data['count'], 1)

    def test_combined_filters(self):
        self._authenticate(self.admin)
        response = self.client.get(
            '/api/venues/?name=quadra&venue_status_name=OPERATIONAL'
        )
        self.assertEqual(response.data['count'], 1)
