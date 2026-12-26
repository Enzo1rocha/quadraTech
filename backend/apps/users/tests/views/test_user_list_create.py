from rest_framework import status

from apps.users.models import User
from apps.users.tests.base import AuthBaseTestCase


class UserListByAdminTests(AuthBaseTestCase):

    def test_admin_can_list_users(self):
        self._authenticate(self.admin)
        response = self.client.get('/api/auth/users/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 4)

    def test_admin_sees_all_roles(self):
        self._authenticate(self.admin)
        response = self.client.get('/api/auth/users/')
        roles = {u['role'] for u in response.data['results']}
        self.assertEqual(roles, {'ADMIN', 'DIRECTOR', 'SUPPORT', 'TEACHER'})

    def test_admin_list_excludes_inactive(self):
        self.teacher.is_active = False
        self.teacher.save()
        self._authenticate(self.admin)
        response = self.client.get('/api/auth/users/')
        ids = [u['id'] for u in response.data['results']]
        self.assertNotIn(str(self.teacher.id), ids)


class UserListByDirectorTests(AuthBaseTestCase):

    def test_director_can_list_users(self):
        self._authenticate(self.director)
        response = self.client.get('/api/auth/users/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_director_list_excludes_admin(self):
        self._authenticate(self.director)
        response = self.client.get('/api/auth/users/')
        ids = [u['id'] for u in response.data['results']]
        self.assertNotIn(str(self.admin.id), ids)

    def test_director_list_excludes_other_directors(self):
        other_director = self._make_another_user(role='DIRECTOR')
        self._authenticate(self.director)
        response = self.client.get('/api/auth/users/')
        ids = [u['id'] for u in response.data['results']]
        self.assertNotIn(str(other_director.id), ids)

    def test_director_list_includes_self(self):
        self._authenticate(self.director)
        response = self.client.get('/api/auth/users/')
        ids = [u['id'] for u in response.data['results']]
        self.assertIn(str(self.director.id), ids)

    def test_director_list_includes_teacher_and_support(self):
        self._authenticate(self.director)
        response = self.client.get('/api/auth/users/')
        ids = [u['id'] for u in response.data['results']]
        self.assertIn(str(self.teacher.id), ids)
        self.assertIn(str(self.support.id), ids)


class UserListByTeacherTests(AuthBaseTestCase):

    def test_teacher_cannot_list_users(self):
        self._authenticate(self.teacher)
        response = self.client.get('/api/auth/users/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class UserListBySupportTests(AuthBaseTestCase):

    def test_support_cannot_list_users(self):
        self._authenticate(self.support)
        response = self.client.get('/api/auth/users/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class UserListUnauthenticatedTests(AuthBaseTestCase):

    def test_unauthenticated_cannot_list(self):
        response = self.client.get('/api/auth/users/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class UserCreateByAdminTests(AuthBaseTestCase):

    def test_admin_can_create_any_role(self):
        self._authenticate(self.admin)
        for role in ('ADMIN', 'DIRECTOR', 'TEACHER', 'SUPPORT'):
            response = self.client.post(
                '/api/auth/users/',
                self._create_user_payload(role=role),
            )
            self.assertEqual(
                response.status_code,
                status.HTTP_201_CREATED,
                f'Failed to create {role}',
            )

    def test_admin_create_persists_password_hashed(self):
        self._authenticate(self.admin)
        payload = self._create_user_payload(role='TEACHER')
        response = self.client.post('/api/auth/users/', payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email=payload['email'])
        self.assertTrue(user.check_password(payload['password']))


class UserCreateByDirectorTests(AuthBaseTestCase):

    def test_director_can_create_teacher(self):
        self._authenticate(self.director)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='TEACHER'),
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_director_can_create_support(self):
        self._authenticate(self.director)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='SUPPORT'),
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_director_cannot_create_admin(self):
        self._authenticate(self.director)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='ADMIN'),
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_director_cannot_create_director(self):
        self._authenticate(self.director)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='DIRECTOR'),
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class UserCreateByTeacherTests(AuthBaseTestCase):

    def test_teacher_cannot_create_users(self):
        self._authenticate(self.teacher)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='TEACHER'),
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class UserCreateBySupportTests(AuthBaseTestCase):

    def test_support_cannot_create_users(self):
        self._authenticate(self.support)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='TEACHER'),
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class UserCreateUnauthenticatedTests(AuthBaseTestCase):

    def test_unauthenticated_cannot_create(self):
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='TEACHER'),
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
