from uuid import uuid4

from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users.models import User


class AuthBaseTestCase(APITestCase):
    """
    Base comum aos testes de auth/users.

    - Cria 4 usuários fixos (admin, director, support, teacher)
    - Helper `_authenticate` seta cookies JWT
    - Helpers `_create_user_payload` e `_make_another_user` geram dados únicos
    """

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

    # ---------- Helpers ----------

    def _authenticate(self, user):
        refresh = RefreshToken.for_user(user)
        self.client.cookies['access_token'] = str(refresh.access_token)
        self.client.cookies['refresh_token'] = str(refresh)

    def _create_user_payload(self, role='TEACHER', email=None, telephone=None):
        uid = uuid4().hex[:8]
        return {
            'name': f'New {role.title()} {uid}',
            'email': email or f'new-{uid}@test.com',
            'password': 'senha123456',
            'role': role,
            'position': role.title(),
            'telephone': telephone or f'9{uid}',
        }

    def _make_another_user(self, role='TEACHER', email=None, telephone=None):
        uid = uuid4().hex[:8]
        return User.objects.create_user(
            email=email or f'extra-{uid}@test.com',
            password='senha123456',
            name=f'Extra {role.title()} {uid}',
            role=role,
            position=role.title(),
            telephone=telephone or f'9{uid}',
        )
