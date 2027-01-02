
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ModelViewSet
from django.db.models.deletion import ProtectedError
from rest_framework.exceptions import ValidationError

from apps.classes.models import Class, ClassShift
from apps.users.permissions import IsAdmin, IsDirector
from .serializers import ClassSerializer, ClassShiftSerializer

from django.db import transaction

from apps.activity_logs.models import ActivityLog
from apps.activity_logs.services import create_log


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
    - DELETE: soft delete (is_active=False)

    Ref: SRS seção 4, RF-CLS-06, RN-18.
    """
    serializer_class = ClassSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]

        return [
            (IsAuthenticated & (IsAdmin | IsDirector))()
        ]

    def get_queryset(self):
        qs = Class.objects.select_related('shift')

        if self.action == 'list':
            is_active = self.request.query_params.get('is_active', 'true')
            if is_active == 'true':
                qs = qs.filter(is_active=True)
            elif is_active == 'false':
                qs = qs.filter(is_active=False)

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
            days_list = [
                d.strip().upper() for d in class_days.split(',') if d.strip()
            ]
            if days_list:
                qs = qs.filter(class_days__overlap=days_list)

        year = self.request.query_params.get('year')
        if year:
            qs = qs.filter(acronym_and_year__icontains=year)

        acronym = self.request.query_params.get('acronym')
        if acronym:
            qs = qs.filter(acronym_and_year__icontains=acronym)

        return qs

    @transaction.atomic
    def perform_create(self, serializer):
        instance = serializer.save()
        create_log(
            user=self.request.user,
            action_type=ActivityLog.ActionChoices.CREATE,
            entity_type=ActivityLog.EntityChoices.CLASS,
            entity_id=instance.id,
            description=(
                f'{self.request.user.name} criou a turma '
                f'{instance.acronym_and_year}'
            ),
            icon='🎓',
        )

    @transaction.atomic
    def perform_update(self, serializer):
        old_acronym = serializer.instance.acronym_and_year
        instance = serializer.save()

        changes = []
        if instance.acronym_and_year != old_acronym:
            changes.append(
                f'acrônimo: {old_acronym} → {instance.acronym_and_year}'
            )

        create_log(
            user=self.request.user,
            action_type=ActivityLog.ActionChoices.UPDATE,
            entity_type=ActivityLog.EntityChoices.CLASS,
            entity_id=instance.id,
            description=(
                f'{self.request.user.name} atualizou a turma '
                f'{instance.acronym_and_year}'
                + (f' ({"; ".join(changes)})' if changes else '')
            ),
            icon='✏️',
        )

    @transaction.atomic
    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])

        create_log(
            user=self.request.user,
            action_type=ActivityLog.ActionChoices.DELETE,
            entity_type=ActivityLog.EntityChoices.CLASS,
            entity_id=instance.id,
            description=(
                f'{self.request.user.name} desativou a turma '
                f'{instance.acronym_and_year}'
            ),
            icon='🗑️',
        )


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

    Nota: ClassShift NÃO tem soft delete (SRS RF-CLS-06 só cobre
    turmas). DELETE é físico mas protegido por PROTECT via Class.shift.

    Ref: SRS seção 4.
    """
    queryset = ClassShift.objects.all()
    serializer_class = ClassShiftSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]

        return [
            (IsAuthenticated & (IsAdmin | IsDirector))()
        ]

    @transaction.atomic
    def perform_create(self, serializer):
        instance = serializer.save()
        create_log(
            user=self.request.user,
            action_type=ActivityLog.ActionChoices.CREATE,
            entity_type=ActivityLog.EntityChoices.CLASS_SHIFT,
            entity_id=instance.id,
            description=(
                f'{self.request.user.name} criou o turno {instance.name}'
            ),
            icon='🕐',
        )

    @transaction.atomic
    def perform_update(self, serializer):
        instance = serializer.save()
        create_log(
            user=self.request.user,
            action_type=ActivityLog.ActionChoices.UPDATE,
            entity_type=ActivityLog.EntityChoices.CLASS_SHIFT,
            entity_id=instance.id,
            description=(
                f'{self.request.user.name} atualizou o turno {instance.name}'
            ),
            icon='🕐',
        )

    @transaction.atomic
    def perform_destroy(self, instance):
        name = instance.name
        entity_id = instance.id

        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError({
                'detail': (
                    'Não é possível excluir este turno, '
                    'pois existem turmas vinculadas a ele.'
                )
            })

        create_log(
            user=self.request.user,
            action_type=ActivityLog.ActionChoices.DELETE,
            entity_type=ActivityLog.EntityChoices.CLASS_SHIFT,
            entity_id=entity_id,
            description=(
                f'{self.request.user.name} deletou o turno {name}'
            ),
            icon='🗑️',
        )
