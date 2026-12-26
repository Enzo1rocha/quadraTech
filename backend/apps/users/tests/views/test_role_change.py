from rest_framework import status

from apps.users.tests.base import AuthBaseTestCase


class AdminRoleChangePositiveTests(AuthBaseTestCase):
    """ADMIN pode alterar o papel de qualquer outro usuário."""

    def test_admin_changes_teacher_to_director(self):
        self._authenticate(self.admin)
        response = self.client.patch(
            f'/api/auth/users/{self.teacher.id}/',
            {'role': 'DIRECTOR'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.teacher.refresh_from_db()
        self.assertEqual(self.teacher.role, 'DIRECTOR')

    def test_admin_changes_teacher_to_support(self):
        self._authenticate(self.admin)
        response = self.client.patch(
            f'/api/auth/users/{self.teacher.id}/',
            {'role': 'SUPPORT'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.teacher.refresh_from_db()
        self.assertEqual(self.teacher.role, 'SUPPORT')

    def test_admin_changes_teacher_to_admin(self):
        self._authenticate(self.admin)
        response = self.client.patch(
            f'/api/auth/users/{self.teacher.id}/',
            {'role': 'ADMIN'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.teacher.refresh_from_db()
        self.assertEqual(self.teacher.role, 'ADMIN')

    def test_admin_changes_role_via_put(self):
        self._authenticate(self.admin)
        response = self.client.put(
            f'/api/auth/users/{self.teacher.id}/',
            {
                'name': self.teacher.name,
                'position': self.teacher.position,
                'telephone': self.teacher.telephone,
                'role': 'DIRECTOR',
            },
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.teacher.refresh_from_db()
        self.assertEqual(self.teacher.role, 'DIRECTOR')

    def test_admin_changes_other_admin_role(self):
        other_admin = self._make_another_user(role='ADMIN')
        self._authenticate(self.admin)
        response = self.client.patch(
            f'/api/auth/users/{other_admin.id}/',
            {'role': 'TEACHER'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        other_admin.refresh_from_db()
        self.assertEqual(other_admin.role, 'TEACHER')


class AdminRoleChangeSelfTests(AuthBaseTestCase):
    """ADMIN não pode alterar o próprio papel."""

    def test_admin_cannot_demote_self(self):
        self._authenticate(self.admin)
        response = self.client.patch(
            f'/api/auth/users/{self.admin.id}/',
            {'role': 'TEACHER'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, 'ADMIN')

    def test_admin_sending_same_role_on_self_is_noop(self):
        """Enviar o próprio papel atual não é erro — é no-op."""
        self._authenticate(self.admin)
        response = self.client.patch(
            f'/api/auth/users/{self.admin.id}/',
            {'role': 'ADMIN'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, 'ADMIN')

    def test_admin_can_edit_self_without_role(self):
        self._authenticate(self.admin)
        response = self.client.patch(
            f'/api/auth/users/{self.admin.id}/',
            {'name': 'New Admin Name'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.name, 'New Admin Name')
        self.assertEqual(self.admin.role, 'ADMIN')


class NonAdminRoleChangeTests(AuthBaseTestCase):
    """Não-ADMIN não pode alterar papel de ninguém, nem de si."""

    def test_director_cannot_change_teacher_role(self):
        self._authenticate(self.director)
        response = self.client.patch(
            f'/api/auth/users/{self.teacher.id}/',
            {'role': 'DIRECTOR'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.teacher.refresh_from_db()
        self.assertEqual(self.teacher.role, 'TEACHER')

    def test_director_cannot_change_own_role(self):
        self._authenticate(self.director)
        response = self.client.patch(
            f'/api/auth/users/{self.director.id}/',
            {'role': 'ADMIN'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_teacher_cannot_change_own_role(self):
        self._authenticate(self.teacher)
        response = self.client.patch(
            f'/api/auth/users/{self.teacher.id}/',
            {'role': 'ADMIN'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_change_own_role(self):
        self._authenticate(self.support)
        response = self.client.patch(
            f'/api/auth/users/{self.support.id}/',
            {'role': 'ADMIN'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class InvalidRoleTests(AuthBaseTestCase):

    def test_invalid_role_returns_400(self):
        self._authenticate(self.admin)
        response = self.client.patch(
            f'/api/auth/users/{self.teacher.id}/',
            {'role': 'SUPER_ADMIN'},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
