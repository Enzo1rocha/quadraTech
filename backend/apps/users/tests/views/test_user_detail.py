from rest_framework import status

from apps.users.tests.base import AuthBaseTestCase


class UserDetailGetTests(AuthBaseTestCase):

    def test_self_get_any_role(self):
        for user in (self.admin, self.director, self.support, self.teacher):
            self._authenticate(user)
            response = self.client.get(f'/api/auth/users/{user.id}/')
            self.assertEqual(
                response.status_code,
                status.HTTP_200_OK,
                f'Failed for {user.role}',
            )

    def test_admin_get_any_user(self):
        self._authenticate(self.admin)
        for target in (self.director, self.support, self.teacher):
            response = self.client.get(f'/api/auth/users/{target.id}/')
            self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_director_get_teacher_and_support(self):
        self._authenticate(self.director)
        for target in (self.teacher, self.support):
            response = self.client.get(f'/api/auth/users/{target.id}/')
            self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_director_cannot_get_admin(self):
        self._authenticate(self.director)
        response = self.client.get(f'/api/auth/users/{self.admin.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_teacher_cannot_get_other(self):
        self._authenticate(self.teacher)
        response = self.client.get(f'/api/auth/users/{self.support.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class UserDetailUpdateTests(AuthBaseTestCase):

    def test_self_edit_any_role(self):
        for user in (self.admin, self.director, self.support, self.teacher):
            self._authenticate(user)
            response = self.client.patch(
                f'/api/auth/users/{user.id}/',
                {'name': f'Renamed {user.role}'},
            )
            self.assertEqual(
                response.status_code,
                status.HTTP_200_OK,
                f'Failed for {user.role}',
            )

    def test_admin_edit_any(self):
        self._authenticate(self.admin)
        for target in (self.director, self.support, self.teacher):
            response = self.client.patch(
                f'/api/auth/users/{target.id}/',
                {'name': f'Renamed {target.role}'},
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_director_edit_teacher_and_support(self):
        self._authenticate(self.director)
        for target in (self.teacher, self.support):
            response = self.client.patch(
                f'/api/auth/users/{target.id}/',
                {'name': 'Renamed'},
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_director_cannot_edit_admin(self):
        self._authenticate(self.director)
        response = self.client.patch(
            f'/api/auth/users/{self.admin.id}/',
            {'name': 'Hacked'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_teacher_cannot_edit_other(self):
        self._authenticate(self.teacher)
        response = self.client.patch(
            f'/api/auth/users/{self.support.id}/',
            {'name': 'Hacked'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
