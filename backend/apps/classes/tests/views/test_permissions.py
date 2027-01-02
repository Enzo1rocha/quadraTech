from rest_framework import status

from apps.classes.models import ClassShift
from apps.classes.tests.base import ClassesBaseTestCase


class ClassPermissionsTests(ClassesBaseTestCase):

    def test_any_authenticated_can_list_classes(self):
        self._class()
        self._authenticate(self.teacher)
        response = self.client.get('/api/classes/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_any_authenticated_can_retrieve_class(self):
        c = self._class()
        self._authenticate(self.teacher)
        response = self.client.get(f'/api/classes/{c.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_create_class(self):
        self._authenticate(self.admin)
        response = self.client.post('/api/classes/', self._class_payload())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_director_can_create_class(self):
        self._authenticate(self.director)
        response = self.client.post('/api/classes/', self._class_payload())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_teacher_cannot_create_class(self):
        self._authenticate(self.teacher)
        response = self.client.post('/api/classes/', self._class_payload())
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_create_class(self):
        """SRS seção 4: SUPPORT não gerencia turmas."""
        self._authenticate(self.support)
        response = self.client.post('/api/classes/', self._class_payload())
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_update_class(self):
        c = self._class()
        self._authenticate(self.admin)
        response = self.client.patch(
            f'/api/classes/{c.id}/', {'course_name': 'Novo'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_support_cannot_update_class(self):
        c = self._class()
        self._authenticate(self.support)
        response = self.client.patch(
            f'/api/classes/{c.id}/', {'course_name': 'Hacked'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_teacher_cannot_delete_class(self):
        c = self._class()
        self._authenticate(self.teacher)
        response = self.client.delete(f'/api/classes/{c.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_delete_class(self):
        c = self._class()
        self._authenticate(self.support)
        response = self.client.delete(f'/api/classes/{c.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_cannot_list(self):
        response = self.client.get('/api/classes/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ClassShiftPermissionsTests(ClassesBaseTestCase):

    def test_any_authenticated_can_list_shifts(self):
        self._authenticate(self.teacher)
        response = self.client.get('/api/class-shifts/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_create_shift(self):
        self._authenticate(self.admin)
        response = self.client.post(
            '/api/class-shifts/', {'name': 'INTEGRAL'},
        )
        # INTEGRAL já existe do setUp → 400 (unique)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_director_can_create_valid_new_shift(self):
        # Cria um novo sem conflito (remove integral)
        ClassShift.objects.filter(name='INTEGRAL').delete()
        self._authenticate(self.director)
        response = self.client.post(
            '/api/class-shifts/', {'name': 'INTEGRAL'},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_teacher_cannot_create_shift(self):
        ClassShift.objects.filter(name='INTEGRAL').delete()
        self._authenticate(self.teacher)
        response = self.client.post(
            '/api/class-shifts/', {'name': 'INTEGRAL'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_create_shift(self):
        ClassShift.objects.filter(name='INTEGRAL').delete()
        self._authenticate(self.support)
        response = self.client.post(
            '/api/class-shifts/', {'name': 'INTEGRAL'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_duplicate_name_returns_400(self):
        self._authenticate(self.admin)
        response = self.client.post(
            '/api/class-shifts/', {'name': 'MORNING'},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('name', response.data)

    def test_invalid_name_returns_400(self):
        self._authenticate(self.admin)
        response = self.client.post(
            '/api/class-shifts/', {'name': 'INVALIDO'},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
