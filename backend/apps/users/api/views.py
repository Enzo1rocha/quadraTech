from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from django.core.exceptions import ValidationError as DjangoValidationError

from apps.users.permissions import (
    CanManageUsers,
    CanCreateUserWithRole,
    CanEditUser,
    CanDeactivateUser,
)

from apps.users.services.avatar import (
    AvatarValidationError,
    delete_avatar_by_url,
    upload_avatar,
)

from apps.users.api.throttles import (
    PasswordResetConfirmThrottle,
    PasswordResetRequestThrottle
)

from rest_framework_simplejwt.tokens import RefreshToken
from apps.users.models import User
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateAPIView,
    DestroyAPIView,
    GenericAPIView,
)
from django.db.models import Q

from apps.users.services.password_reset import (
    confirm_password_reset,
    request_password_reset,
)

from .serializers import (
    LoginSerializer,
    MeSerializer,
    UserListSerializer,
    CreateUserSerializer,
    UpdateUserSerializer,
    MessageSerializer,
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer,
)

from drf_spectacular.utils import extend_schema
from apps.activity_logs.services import create_log
from apps.activity_logs.models import ActivityLog



@extend_schema(
    tags=['auth'],
    summary='Login do usuário',
    request=LoginSerializer,
    responses={200: MessageSerializer},
)
class LoginView(GenericAPIView):

    def post(self, request):
        serializer_class = LoginSerializer(data=request.data)
        serializer_class.is_valid(raise_exception=True)

        user = serializer_class.validated_data['user']
        refresh = RefreshToken.for_user(user)

        response = Response(
            {'message': 'Login realizado com sucesso'},
            status=status.HTTP_200_OK,
        )

        response.set_cookie(
            key='access_token',
            value=str(refresh.access_token),
            httponly=True,
            secure=False,  # True em produção
            samesite='Lax',
        )
        response.set_cookie(
            key='refresh_token',
            value=str(refresh),
            httponly=True,
            secure=False,  # True em produção
            samesite='Lax',
        )

        create_log(
            user=user,
            action_type=ActivityLog.ActionChoices.LOGIN,
            entity_type=ActivityLog.EntityChoices.USER,
            entity_id=user.id,
            description=f'{user.name} fez login',
            icon='🔑',
        )

        return response


@extend_schema(
    tags=['auth'],
    summary='Logout do usuário',
    responses={200: MessageSerializer},
)
class LogoutView(GenericAPIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.COOKIES.get('refresh_token')

        if refresh_token:
            token = RefreshToken(refresh_token)
            token.blacklist()

        response = Response({'message': 'Logout realizado com sucesso'})
        response.delete_cookie('access_token')
        response.delete_cookie('refresh_token')

        create_log(
            user=request.user,
            action_type=ActivityLog.ActionChoices.LOGOUT,
            entity_type=ActivityLog.EntityChoices.USER,
            entity_id=request.user.id,
            description=f'{request.user.name} fez logout',
            icon='🚪',
        )

        return response


@extend_schema(
    tags=['auth'],
    summary='Renovação do token',
    responses={200: MessageSerializer},
)
class RefreshView(GenericAPIView):

    def post(self, request):
        refresh_token = request.COOKIES.get('refresh_token')

        if not refresh_token:
            return Response(
                {'error': 'Refresh token não encontrado'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            refresh = RefreshToken(refresh_token)
            access_token = str(refresh.access_token)

            response = Response({'message': 'Token renovado'})
            response.set_cookie(
                key='access_token',
                value=access_token,
                httponly=True,
                secure=False,  # True em produção
                samesite='Lax',
            )
            return response
        except TokenError:
            return Response(
                {'error': 'Refresh token inválido'},
                status=status.HTTP_401_UNAUTHORIZED,
            )


@extend_schema(
    tags=['auth'],
    summary='Retorna os dados do usuário autenticado',
    responses={200: MeSerializer},
)
class MeView(GenericAPIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = MeSerializer(request.user)
        return Response(serializer.data)


@extend_schema(
    tags=['auth'],
    summary="Lista de usuários e criação de usuário",
    request=CreateUserSerializer,
)
class UserListCreateView(ListCreateAPIView):
    """
    - GET: ADMIN e DIRECTOR (DIRECTOR só vê TEACHER/SUPPORT + self).
    - POST: ADMIN cria qualquer; DIRECTOR só cria TEACHER/SUPPORT.

    Ref: SRS seção 4.
    """

    permission_classes = [
        IsAuthenticated & CanManageUsers & CanCreateUserWithRole,
    ]

    def get_queryset(self):
        qs = User.objects.filter(is_active=True)
        if self.request.user.role == 'DIRECTOR':
            qs = qs.filter(
                Q(role__in=('TEACHER', 'SUPPORT')) | Q(id=self.request.user.id)
            )
        return qs

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CreateUserSerializer
        return UserListSerializer


@extend_schema(
    tags=['auth'],
    summary='Detalhes do usuário e atualização',
    request=UpdateUserSerializer,
)
class UserDetailView(RetrieveUpdateAPIView):
    """
    - ADMIN: vê e edita qualquer usuário.
    - DIRECTOR: vê e edita TEACHER/SUPPORT.
    - Qualquer autenticado: vê e edita a si mesmo.

    Ref: SRS seção 4.
    """

    queryset = User.objects.all()
    permission_classes = [IsAuthenticated & CanEditUser]
    serializer_class = UpdateUserSerializer

    def perform_update(self, serializer):
        instance = serializer.save()
        create_log(
            user=self.request.user,
            action_type=ActivityLog.ActionChoices.UPDATE,
            entity_type=ActivityLog.EntityChoices.USER,
            entity_id=instance.id,
            description=(
                f'{self.request.user.name} atualizou os dados do usuário '
                f'{instance.name}'
            ),
            icon='👤',
        )


@extend_schema(
    tags=['auth'],
    summary='Desativa um usuário',
)
class UserDeactivateView(DestroyAPIView):
    """
    - ADMIN: desativa qualquer usuário.
    - DIRECTOR: desativa TEACHER/SUPPORT.
    - Sem self-deactivate.
    - TEACHER/SUPPORT: não desativam ninguém.

    Ref: SRS seção 4.
    """

    queryset = User.objects.all()
    permission_classes = [IsAuthenticated & CanDeactivateUser]

    def perform_destroy(self, instance):
        instance.is_active = False
        create_log(
            user=self.request.user,
            action_type=ActivityLog.ActionChoices.DELETE,
            entity_type=ActivityLog.EntityChoices.USER,
            entity_id=instance.id,
            description=(
                f'{self.request.user.name} desativou o usuário '
                f'{instance.name}'
            ),
            icon='👤',
        )
        instance.save()


@extend_schema(
    tags=['auth'],
    summary='Solicita recuperação de senha',
    request=PasswordResetRequestSerializer,
    responses={200: MessageSerializer},
)
class PasswordResetRequestView(GenericAPIView):
    """
    Solicita envio de e-mail com link de recuperação.

    Por segurança, SEMPRE retorna 200 com a mesma mensagem,
    mesmo que o e-mail não exista (anti-enumeração).

    Ref: RF-AUTH-07.
    """
    permission_classes = []
    throttle_classes = [PasswordResetRequestThrottle]
    serializer_class = PasswordResetRequestSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        request_password_reset(serializer.validated_data['email'])

        return Response({
            'message': (
                'Se o e-mail estiver cadastrado, você receberá '
                'instruções para redefinir a senha.'
            ),
        })

@extend_schema(
    tags=['auth'],
    summary='Confirma recuperação de senha com token',
    request=PasswordResetConfirmSerializer,
    responses={200: MessageSerializer},
)
class PasswordResetConfirmView(GenericAPIView):
    """
    Valida o token e define a nova senha.
    """
    permission_classes = []
    throttle_classes = [PasswordResetConfirmThrottle]
    serializer_class = PasswordResetConfirmSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            user = confirm_password_reset(
                token_plain=serializer.validated_data['token'],
                new_password=serializer.validated_data['new_password'],
            )
        except DjangoValidationError as exc:
            messages = getattr(exc, 'messages', None)
            detail = messages[0] if messages else str(exc)
            return Response(
                {'detail': detail},
                status=status.HTTP_400_BAD_REQUEST,
            )

        create_log(
            user=user,
            action_type=ActivityLog.ActionChoices.UPDATE,
            entity_type=ActivityLog.EntityChoices.USER,
            entity_id=user.id,
            description=f'{user.name} redefiniu a própria senha via recuperação',
            icon='🔐',
        )

        return Response({
            'message': 'Senha redefinida com sucesso. Faça login novamente.',
        })

@extend_schema(
    tags=['auth'],
    summary='Upload de imagem de perfil',
    request={
        'multipart/form-data': {
            'type': 'object',
            'properties': {
                'file': {'type': 'string', 'format': 'binary'},
            },
        },
    },
    responses={200: MeSerializer},
)
class AvatarUploadView(GenericAPIView):
    """
    Recebe imagem multipart, processa e armazena no MinIO.

    - Formatos: JPEG, PNG, WebP
    - Tamanho máximo: 2 MB
    - Redimensiona para 512x512 (square crop) + comprime
    - Salva novo, deleta anterior (se existir)
    - Retorna dados atualizados do usuário

    Ref: RF-AUTH-08, RN-28, RN-29.
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response(
                {'detail': 'Nenhum arquivo enviado. Use o campo "file".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            new_url = upload_avatar(request.user, file)
        except AvatarValidationError as exc:
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:
            return Response(
                {'detail': f'Erro ao processar imagem: {exc}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        old_url = request.user.profile_image_url

        request.user.profile_image_url = new_url
        request.user.save(update_fields=['profile_image_url', 'updated_at'])

        if old_url and old_url != new_url:
            delete_avatar_by_url(old_url)

        create_log(
            user=request.user,
            action_type=ActivityLog.ActionChoices.UPDATE,
            entity_type=ActivityLog.EntityChoices.USER,
            entity_id=request.user.id,
            description=f'{request.user.name} atualizou a imagem de perfil',
            icon='🖼️',
        )

        return Response(MeSerializer(request.user).data)
