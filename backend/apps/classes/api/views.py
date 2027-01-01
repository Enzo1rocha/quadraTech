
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
    Filtros (query params):
    - ?course_name=<icontains>
    - ?shift=<uuid>                    — ID do ClassShift
    - ?shift_name=<str>                — ex: MORNING
    - ?class_days=MON,WED              — overlap (has any of these days)
    - ?year=<icontains>                — busca em acronym_and_year
    - ?acronym=<icontains>             — busca em acronym_and_year
    - ?is_active=true|false|all        — default: true (só em list)
    """
    serializer_class = ClassSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        return [(IsAuthenticated & (IsAdmin | IsDirector))()]



    def get_queryset(self):
        qs = Class.objects.select_related('shift')

        # is_active default filter — só em listagem
        if self.action == 'list':
            is_active = self.request.query_params.get('is_active', 'true')
            if is_active == 'true':
                qs = qs.filter(is_active=True)
            elif is_active == 'false':
                qs = qs.filter(is_active=False)
            # 'all' → sem filtro

        course_name = self.request.query_params.get('course_name')
        if course_name:
            qs = qs.filter(course_name__icontains=course_name)

        shift = self.request.query_params.get('shift')
        if shift:
            qs = qs.filter(shift_id=shift)

        shift_name = self.request.query_params.get('shift_name')
        if shift_name:
            qs = qs.filter(shift__name=shift_name)

        class_days = self.request.query_params.get('class_days')
        if class_days:
            days_list = [d.strip().upper() for d in class_days.split(',') if d.strip()]
            if days_list:
                qs = qs.filter(class_days__overlap=days_list)

        year = self.request.query_params.get('year')
        if year:
            qs = qs.filter(acronym_and_year__icontains=year)

        acronym = self.request.query_params.get('acronym')
        if acronym:
            qs = qs.filter(acronym_and_year__icontains=acronym)

        return qs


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
