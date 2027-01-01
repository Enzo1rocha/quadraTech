
from django.db import transaction
from django.db.models.deletion import ProtectedError

from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from apps.users.permissions import IsAdmin, IsDirector, IsSupport
from apps.venues.models import Venue, VenueStatus, VenueType
from apps.venues.api.serializers import (
    VenueSerializer,
    VenueStatusSerializer,
    VenueTypeSerializer,
)
from apps.activity_logs.services import create_log
from apps.activity_logs.models import ActivityLog


# ============================================================
# VenueType
# ============================================================

class VenueTypeListCreateView(generics.ListCreateAPIView):
    """
    CRUD de tipos de local.

    - GET: qualquer autenticado
    - POST: ADMIN/DIRECTOR
    """
    queryset = VenueType.objects.all()
    serializer_class = VenueTypeSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [
                (IsAuthenticated & (IsAdmin | IsDirector))()
            ]

        return [IsAuthenticated()]


class VenueTypeDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Detalhe/edição/deleção de tipo de local.
    Apenas ADMIN/DIRECTOR.
    """
    queryset = VenueType.objects.all()
    serializer_class = VenueTypeSerializer
    permission_classes = [
        IsAuthenticated & (IsAdmin | IsDirector)
    ]

    def perform_destroy(self, instance):
        """
        Impede a exclusão de tipos que estejam vinculados
        a locais existentes.
        """
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError(
                'Não é possível excluir um tipo de local que está em uso.'
            )


# ============================================================
# VenueStatus
# ============================================================

class VenueStatusListCreateView(generics.ListCreateAPIView):
    queryset = VenueStatus.objects.all()
    serializer_class = VenueStatusSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [
                (IsAuthenticated & (IsAdmin | IsDirector))()
            ]

        return [IsAuthenticated()]


class VenueStatusDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = VenueStatus.objects.all()
    serializer_class = VenueStatusSerializer
    permission_classes = [
        IsAuthenticated & (IsAdmin | IsDirector)
    ]


# ============================================================
# Venue
# ============================================================

class VenueListCreateView(generics.ListCreateAPIView):
    """
    Listagem + criação de locais.

    Filtros (query params):
    - ?name=<str>              — busca por nome (icontains)
    - ?venue_type=<uuid>       — filtro por tipo (ID)
    - ?venue_status=<uuid>     — filtro por status (ID)
    - ?venue_status_name=<str> — filtro por status
    - ?is_active=true|false|all — default: true

        true  → só ativos
        false → só inativos
        all   → todos

    Permissões:
    - GET: qualquer autenticado
    - POST: ADMIN/DIRECTOR
    """
    serializer_class = VenueSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [
                (IsAuthenticated & (IsAdmin | IsDirector))()
            ]

        return [IsAuthenticated()]

    def get_queryset(self):
        qs = Venue.objects.select_related(
            'venue_type',
            'venue_status',
        )

        # is_active filter (default: true)
        is_active = self.request.query_params.get('is_active', 'true')

        if is_active == 'true':
            qs = qs.filter(is_active=True)

        elif is_active == 'false':
            qs = qs.filter(is_active=False)

        # 'all' → no filter

        name = self.request.query_params.get('name')
        if name:
            qs = qs.filter(name__icontains=name)

        venue_type = self.request.query_params.get('venue_type')
        if venue_type:
            qs = qs.filter(venue_type_id=venue_type)

        venue_status = self.request.query_params.get('venue_status')
        if venue_status:
            qs = qs.filter(venue_status_id=venue_status)

        venue_status_name = self.request.query_params.get(
            'venue_status_name'
        )
        if venue_status_name:
            qs = qs.filter(venue_status__name=venue_status_name)

        return qs


    def perform_create(self, serializer):
        instance = serializer.save()
        create_log(
            user=self.request.user,
            action_type=ActivityLog.ActionChoices.CREATE,
            entity_type=ActivityLog.EntityChoices.VENUE,
            entity_id=instance.id,
            description=(
                f'{self.request.user.name} criou o local {instance.name}'
            ),
            icon='🏟️',
        )


class VenueDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Detalhe/edição/soft-delete de local.

    Permissões:
    - GET: qualquer autenticado
    - PUT/PATCH:
        * Só ADMIN/DIRECTOR para qualquer campo
        * SUPPORT permitido se os campos enviados forem
          um subconjunto de {'venue_status'}
    - DELETE: ADMIN/DIRECTOR (soft delete → is_active=False)

    Ref: RF-VEN-03, RF-VEN-07, RF-VEN-09, RN-18.
    """
    queryset = Venue.objects.select_related(
        'venue_type',
        'venue_status',
    )
    serializer_class = VenueSerializer

    def get_permissions(self):
        if self.request.method in ('PUT', 'PATCH'):
            data = self.request.data

            if isinstance(data, dict) and set(data.keys()) <= {
                'venue_status'
            }:
                # Apenas alteração de status:
                # ADMIN, DIRECTOR ou SUPPORT.
                return [
                    (
                        IsAuthenticated
                        & (IsAdmin | IsDirector | IsSupport)
                    )()
                ]

            # Qualquer outro campo:
            # somente ADMIN ou DIRECTOR.
            return [
                (IsAuthenticated & (IsAdmin | IsDirector))()
            ]

        if self.request.method == 'DELETE':
            return [
                (IsAuthenticated & (IsAdmin | IsDirector))()
            ]

        return [IsAuthenticated()]

    @transaction.atomic
    def perform_update(self, serializer):
        old_name = serializer.instance.name
        old_status = serializer.instance.venue_status.name
        instance = serializer.save()

        changes = []
        if instance.name != old_name:
            changes.append(f'nome: {old_name} → {instance.name}')

        # Cascade só quando status realmente mudou
        if instance.venue_status.name != old_status:
            changes.append(
                f'status: {old_status} → {instance.venue_status.name}'
            )

            # Só dispara cascade se o novo status for MAINTENANCE ou BLOCKED
            if instance.venue_status.name in ('MAINTENANCE', 'BLOCKED'):
                from apps.venues.services import handle_venue_status_change
                handle_venue_status_change(
                    venue=instance,
                    old_status_name=old_status,
                    new_status_name=instance.venue_status.name,
                    user=self.request.user,
                )
                # O cascade já loga o ActivityLog com metadata rica
                # Não loga de novo no perform_update
                return

        description = (
            f'{self.request.user.name} atualizou local {instance.name}'
            + (f' ({"; ".join(changes)})' if changes else '')
        )

        create_log(
            user=self.request.user,
            action_type=ActivityLog.ActionChoices.UPDATE,
            entity_type=ActivityLog.EntityChoices.VENUE,
            entity_id=instance.id,
            description=description,
            icon='✏️',
        )

    @transaction.atomic
    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])

        create_log(
            user=self.request.user,
            action_type=ActivityLog.ActionChoices.DELETE,
            entity_type=ActivityLog.EntityChoices.VENUE,
            entity_id=instance.id,
            description=(
                f'{self.request.user.name} desativou o local {instance.name}'
            ),
            icon='🗑️',
        )
