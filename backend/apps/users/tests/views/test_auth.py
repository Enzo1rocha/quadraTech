from rest_framework import status

from apps.users.tests.base import AuthBaseTestCase


class LoginTests(AuthBaseTestCase):

    def test_login_success_sets_cookies(self):
        response = self.client.post('/api/auth/login/', {
            'email': self.teacher.email,
            'password': 'senha123456',
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access_token', response.cookies)
        self.assertIn('refresh_token', response.cookies)

    def test_login_invalid_credentials(self):
        response = self.client.post('/api/auth/login/', {
            'email': self.teacher.email,
            'password': 'wrong-password',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_inactive_user(self):
        self.teacher.is_active = False
        self.teacher.save()
        response = self.client.post('/api/auth/login/', {
            'email': self.teacher.email,
            'password': 'senha123456',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class LogoutTests(AuthBaseTestCase):

    def test_logout_success(self):
        self._authenticate(self.teacher)
        response = self.client.post('/api/auth/logout/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_logout_unauthenticated(self):
        response = self.client.post('/api/auth/logout/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class RefreshTests(AuthBaseTestCase):

    def test_refresh_success(self):
        self._authenticate(self.teacher)
        response = self.client.post('/api/auth/refresh/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access_token', response.cookies)

    def test_refresh_missing_token(self):
        response = self.client.post('/api/auth/refresh/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class MeTests(AuthBaseTestCase):

    def test_me_authenticated(self):
        self._authenticate(self.teacher)
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], self.teacher.email)
        self.assertEqual(response.data['role'], 'TEACHER')

    def test_me_unauthenticated(self):
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
