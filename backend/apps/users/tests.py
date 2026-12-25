from rest_framework.test import APITestCase
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users.models import User


class AuthBaseTestCase(APITestCase):
    """Base com fixtures comuns aos testes de auth."""

    def setUp(self):
        self.admin = User.objects.create_user(
            email='admin@test.com',
            password='senha123456',
            name='Admin User',
            role='ADMIN',
            position='Admin',
            telephone='11111111111',
        )
        self.director = User.objects.create_user(
            email='director@test.com',
            password='senha123456',
            name='Director User',
            role='DIRECTOR',
            position='Director',
            telephone='22222222222',
        )
        self.support = User.objects.create_user(
            email='support@test.com',
            password='senha123456',
            name='Support User',
            role='SUPPORT',
            position='Support',
            telephone='33333333333',
        )
        self.teacher = User.objects.create_user(
            email='teacher@test.com',
            password='senha123456',
            name='Teacher User',
            role='TEACHER',
            position='Teacher',
            telephone='44444444444',
        )

    def _authenticate(self, user):
        refresh = RefreshToken.for_user(user)
        self.client.cookies['access_token'] = str(refresh.access_token)
        self.client.cookies['refresh_token'] = str(refresh)

    # Helpers para POST de criação
    def _create_user_payload(self, role='TEACHER', email='new@test.com',
                             telephone='99999999999'):
        return {
            'name': f'New {role.title()}',
            'email': email,
            'password': 'senha123456',
            'role': role,
            'position': role.title(),
            'telephone': telephone,
        }


# ============================================================
# SUPPORT — não gerencia usuários (SRS seção 4)
# ============================================================

class SupportCannotManageUsersTests(AuthBaseTestCase):
    """
    SUPPORT não pode listar, criar, editar (outros) nem desativar usuários.
    Pode apenas editar o próprio perfil (self-edit).

    Ref: SRS seção 4 — CRUD de usuários é exclusivo de ADMIN/DIRECTOR.
    """

    # ---------- LIST ----------
    def test_support_cannot_list_users(self):
        self._authenticate(self.support)
        response = self.client.get('/api/auth/users/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # ---------- CREATE ----------
    def test_support_cannot_create_teacher(self):
        self._authenticate(self.support)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='TEACHER'),
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_create_admin(self):
        self._authenticate(self.support)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='ADMIN', telephone='55555555555'),
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_create_director(self):
        self._authenticate(self.support)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='DIRECTOR', telephone='66666666666'),
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # ---------- EDIT ----------
    def test_support_cannot_edit_teacher(self):
        self._authenticate(self.support)
        response = self.client.patch(
            f'/api/auth/users/{self.teacher.id}/',
            {'name': 'Hacked'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.teacher.refresh_from_db()
        self.assertEqual(self.teacher.name, 'Teacher User')

    def test_support_cannot_edit_admin(self):
        self._authenticate(self.support)
        response = self.client.patch(
            f'/api/auth/users/{self.admin.id}/',
            {'name': 'Hacked'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_edit_director(self):
        self._authenticate(self.support)
        response = self.client.patch(
            f'/api/auth/users/{self.director.id}/',
            {'name': 'Hacked'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_can_edit_self(self):
        self._authenticate(self.support)
        response = self.client.patch(
            f'/api/auth/users/{self.support.id}/',
            {'name': 'Updated Support'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.support.refresh_from_db()
        self.assertEqual(self.support.name, 'Updated Support')

    def test_support_can_view_self(self):
        self._authenticate(self.support)
        response = self.client.get(f'/api/auth/users/{self.support.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    # ---------- DEACTIVATE ----------
    def test_support_cannot_deactivate_teacher(self):
        self._authenticate(self.support)
        response = self.client.delete(
            f'/api/auth/users/{self.teacher.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_deactivate_admin(self):
        self._authenticate(self.support)
        response = self.client.delete(
            f'/api/auth/users/{self.admin.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_deactivate_director(self):
        self._authenticate(self.support)
        response = self.client.delete(
            f'/api/auth/users/{self.director.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_support_cannot_deactivate_self(self):
        self._authenticate(self.support)
        response = self.client.delete(
            f'/api/auth/users/{self.support.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


# ============================================================
# DIRECTOR — gerencia TEACHER/SUPPORT, não ADMIN/DIRECTOR
# ============================================================

class DirectorCanManageTeacherAndSupportTests(AuthBaseTestCase):
    """
    DIRECTOR pode CRUD TEACHER/SUPPORT.
    Não pode CRUD ADMIN/DIRECTOR.

    Ref: SRS seção 4.
    """

    # ---------- LIST ----------
    def test_director_can_list_users(self):
        self._authenticate(self.director)
        response = self.client.get('/api/auth/users/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_director_list_excludes_admin_and_other_directors(self):
        other_director = User.objects.create_user(
            email='dir2@test.com',
            password='senha123456',
            name='Director 2',
            role='DIRECTOR',
            position='Director',
            telephone='12121212121',
        )
        self._authenticate(self.director)
        response = self.client.get('/api/auth/users/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [u['id'] for u in response.data['results']]
        self.assertNotIn(str(self.admin.id), ids)
        self.assertNotIn(str(other_director.id), ids)
        self.assertIn(str(self.teacher.id), ids)
        self.assertIn(str(self.support.id), ids)
        # O próprio DIRECTOR aparece
        self.assertIn(str(self.director.id), ids)

    # ---------- CREATE ----------
    def test_director_can_create_teacher(self):
        self._authenticate(self.director)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='TEACHER', telephone='55555555555'),
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_director_can_create_support(self):
        self._authenticate(self.director)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='SUPPORT', telephone='66666666666'),
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_director_cannot_create_admin(self):
        self._authenticate(self.director)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='ADMIN', telephone='77777777777'),
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_director_cannot_create_director(self):
        self._authenticate(self.director)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='DIRECTOR', telephone='88888888888'),
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # ---------- EDIT ----------
    def test_director_can_edit_teacher(self):
        self._authenticate(self.director)
        response = self.client.patch(
            f'/api/auth/users/{self.teacher.id}/',
            {'name': 'Renamed Teacher'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_director_can_edit_support(self):
        self._authenticate(self.director)
        response = self.client.patch(
            f'/api/auth/users/{self.support.id}/',
            {'name': 'Renamed Support'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_director_cannot_edit_admin(self):
        self._authenticate(self.director)
        response = self.client.patch(
            f'/api/auth/users/{self.admin.id}/',
            {'name': 'Hacked'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_director_cannot_edit_other_director(self):
        other_director = User.objects.create_user(
            email='dir2@test.com',
            password='senha123456',
            name='Director 2',
            role='DIRECTOR',
            position='Director',
            telephone='13131313131',
        )
        self._authenticate(self.director)
        response = self.client.patch(
            f'/api/auth/users/{other_director.id}/',
            {'name': 'Hacked'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_director_can_edit_self(self):
        self._authenticate(self.director)
        response = self.client.patch(
            f'/api/auth/users/{self.director.id}/',
            {'name': 'Renamed Director'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    # ---------- DEACTIVATE ----------
    def test_director_can_deactivate_teacher(self):
        self._authenticate(self.director)
        response = self.client.delete(
            f'/api/auth/users/{self.teacher.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.teacher.refresh_from_db()
        self.assertFalse(self.teacher.is_active)

    def test_director_can_deactivate_support(self):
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
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_director_cannot_deactivate_other_director(self):
        other_director = User.objects.create_user(
            email='dir2@test.com',
            password='senha123456',
            name='Director 2',
            role='DIRECTOR',
            position='Director',
            telephone='14141414141',
        )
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


# ============================================================
# ADMIN — gerencia qualquer usuário
# ============================================================

class AdminCanManageAllUsersTests(AuthBaseTestCase):
    """ADMIN pode tudo em gestão de usuários. Ref: SRS seção 4."""

    def test_admin_can_list_users(self):
        self._authenticate(self.admin)
        response = self.client.get('/api/auth/users/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_create_admin(self):
        self._authenticate(self.admin)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='ADMIN', telephone='55555555555'),
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_admin_can_create_director(self):
        self._authenticate(self.admin)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='DIRECTOR', telephone='66666666666'),
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_admin_can_create_teacher(self):
        self._authenticate(self.admin)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='TEACHER', telephone='77777777777'),
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_admin_can_edit_anyone(self):
        self._authenticate(self.admin)
        for target in (self.director, self.support, self.teacher):
            response = self.client.patch(
                f'/api/auth/users/{target.id}/',
                {'name': f'Renamed {target.role}'},
            )
            self.assertEqual(
                response.status_code,
                status.HTTP_200_OK,
                f'Failed for {target.role}',
            )

    def test_admin_can_deactivate_anyone(self):
        self._authenticate(self.admin)
        for target in (self.director, self.support, self.teacher):
            response = self.client.delete(
                f'/api/auth/users/{target.id}/deactivate/'
            )
            self.assertEqual(
                response.status_code,
                status.HTTP_204_NO_CONTENT,
                f'Failed for {target.role}',
            )

    def test_admin_can_deactivate_other_admin(self):
        other_admin = User.objects.create_user(
            email='admin2@test.com',
            password='senha123456',
            name='Admin 2',
            role='ADMIN',
            position='Admin',
            telephone='15151515151',
        )
        self._authenticate(self.admin)
        response = self.client.delete(
            f'/api/auth/users/{other_admin.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


# ============================================================
# TEACHER — não gerencia usuários
# ============================================================

class TeacherCannotManageUsersTests(AuthBaseTestCase):
    """
    TEACHER não pode listar, criar, editar (outros) nem desativar.
    Pode apenas editar o próprio perfil.

    Ref: SRS seção 4.
    """

    def test_teacher_cannot_list_users(self):
        self._authenticate(self.teacher)
        response = self.client.get('/api/auth/users/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_teacher_cannot_create_users(self):
        self._authenticate(self.teacher)
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='TEACHER'),
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_teacher_cannot_edit_other(self):
        self._authenticate(self.teacher)
        response = self.client.patch(
            f'/api/auth/users/{self.support.id}/',
            {'name': 'Hacked'},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_teacher_can_edit_self(self):
        self._authenticate(self.teacher)
        response = self.client.patch(
            f'/api/auth/users/{self.teacher.id}/',
            {'name': 'Renamed Teacher'},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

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


# ============================================================
# ANÔNIMO — não acessa nada
# ============================================================

class UnauthenticatedAccessTests(AuthBaseTestCase):

    def test_unauthenticated_cannot_list_users(self):
        response = self.client.get('/api/auth/users/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthenticated_cannot_create_users(self):
        response = self.client.post(
            '/api/auth/users/',
            self._create_user_payload(role='TEACHER'),
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthenticated_cannot_deactivate_users(self):
        response = self.client.delete(
            f'/api/auth/users/{self.teacher.id}/deactivate/'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)