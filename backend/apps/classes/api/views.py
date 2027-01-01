
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet

from apps.classes.models import Class, ClassShift
from apps.users.permissions import IsAdmin, IsDirector
from .serializers import ClassSerializer, ClassShiftSerializer


@extend_schema(
    tags=['classes'],
    summary='Gerenciar Turmas',
    description=(
        'Permite criar, listar, atualizar e deletar as turmas disponíveis '
        'no sistema, incluindo detalhes como nome, descrição, número de '
        'alunos, dias da semana e horários.'
    ),
)
class ClassViewSet(ModelViewSet):
    """
    - GET (list/retrieve): qualquer autenticado
    - POST/PUT/PATCH/DELETE: ADMIN ou DIRECTOR

    Ref: SRS seção 4 — CRUD de turmas é ADMIN/DIRECTOR apenas.
    """
    queryset = Class.objects.select_related('shift').all()
    serializer_class = ClassSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]

        return [
            (IsAuthenticated & (IsAdmin | IsDirector))()
        ]


@extend_schema(
    tags=['classes'],
    summary='Gerenciar turnos de aulas',
    description=(
        'Permite criar, listar, atualizar e deletar os turnos de aulas '
        'disponíveis no sistema (MORNING, AFTERNOON, EVENING, INTEGRAL).'
    ),
)
class ClassShiftViewSet(ModelViewSet):
    """
    - GET (list/retrieve): qualquer autenticado
    - POST/PUT/PATCH/DELETE: ADMIN ou DIRECTOR

    Ref: SRS seção 4 — CRUD de turnos é ADMIN/DIRECTOR apenas.
    """
    queryset = ClassShift.objects.all()
    serializer_class = ClassShiftSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]

        return [
            (IsAuthenticated & (IsAdmin | IsDirector))()
        ]
