from rest_framework import status

from apps.users.tests.base import AuthBaseTestCase


class DeactivateByAdminTests(AuthBaseTestCase):

    def test_admin_deactivates_director(self):
        self._authenticate(self.admin)
        response = self.client.delete(
            f'/api/auth/users/{self.director.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.director.refresh_from_db()
        self.assertFalse(self.director.is_active)

    def test_admin_deactivates_teacher(self):
        self._authenticate(self.admin)
        response = self.client.delete(
            f'/api/auth/users/{self.teacher.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_admin_deactivates_support(self):
        self._authenticate(self.admin)
        response = self.client.delete(
            f'/api/auth/users/{self.support.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_admin_deactivates_other_admin(self):
        other_admin = self._make_another_user(role='ADMIN')
        self._authenticate(self.admin)
        response = self.client.delete(
            f'/api/auth/users/{other_admin.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_admin_cannot_deactivate_self(self):
        self._authenticate(self.admin)
        response = self.client.delete(
            f'/api/auth/users/{self.admin.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)


class DeactivateByDirectorTests(AuthBaseTestCase):

    def test_director_deactivates_teacher(self):
        self._authenticate(self.director)
        response = self.client.delete(
            f'/api/auth/users/{self.teacher.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_director_deactivates_support(self):
        self._authenticate(self.director)
        response = self.client.delete(
            f'/api/auth/users/{self.support.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_director_cannot_deactivate_admin(self):
        self._authenticate(self.director)
        response = self.client.delete(
            f'/api/auth/users/{self.admin.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_director_cannot_deactivate_other_director(self):
        other_director = self._make_another_user(role='DIRECTOR')
        self._authenticate(self.director)
        response = self.client.delete(
            f'/api/auth/users/{other_director.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_director_cannot_deactivate_self(self):
        self._authenticate(self.director)
        response = self.client.delete(
            f'/api/auth/users/{self.director.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class DeactivateByTeacherTests(AuthBaseTestCase):

    def test_teacher_cannot_deactivate_anyone(self):
        self._authenticate(self.teacher)
        for target in (self.support, self.director, self.admin):
            response = self.client.delete(
                f'/api/auth/users/{target.id}/deactivate/'
            )
            self.assertEqual(
                response.status_code,
                status.HTTP_403_FORBIDDEN,
                f'Failed for {target.role}',
            )


class DeactivateBySupportTests(AuthBaseTestCase):

    def test_support_cannot_deactivate_anyone(self):
        self._authenticate(self.support)
        for target in (self.teacher, self.director, self.admin):
            response = self.client.delete(
                f'/api/auth/users/{target.id}/deactivate/'
            )
            self.assertEqual(
                response.status_code,
                status.HTTP_403_FORBIDDEN,
                f'Failed for {target.role}',
            )


class DeactivateUnauthenticatedTests(AuthBaseTestCase):

    def test_unauthenticated_cannot_deactivate(self):
        response = self.client.delete(
            f'/api/auth/users/{self.teacher.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
