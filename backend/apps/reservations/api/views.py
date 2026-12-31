from rest_framework.generics import ListCreateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import ValidationError
from datetime import datetime
from django.utils import timezone
from collections import defaultdict
from apps.reservations.models import Reservation, CalendarSubscriptionToken
from apps.classes.models import Class
from apps.users.models import User
from apps.venues.models import Venue
from apps.reservations.validators import is_valid_date_range
from apps.reservations.utils import _extract_error_message

from apps.reservations.services import (
    create_reservation,
    cancel_reservation,
    bulk_create_reservations,
    cancel_series,
    generate_calendar_token,
    revoke_calendar_token,
    confirm_early_return,
    report_material_loss,
)
from apps.users.permissions import (
    IsAdmin,
    IsTeacher,
    IsDirector,
    IsSupport
)
from apps.reservations.api.serializers import (
    ReservationCreateSerializer,
    BulkReservationCreateSerializer,
    CancelSeriesSerializer,
    CalendarTokenSerializer,
    ReportLossSerializer
)

from django.http import HttpResponse
from apps.reservations.ics import generate_ics


from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiResponse, OpenApiExample, OpenApiTypes


class ReservationListCreateView(ListCreateAPIView):

    queryset = Reservation.objects.all()

    serializer_class = ReservationCreateSerializer

    permission_classes = [IsAuthenticated & (IsAdmin | IsTeacher | IsDirector | IsSupport)]

    def perform_create(self, serializer):
        reservation = create_reservation(
            serializer.validated_data,
            user=self.request.user,
        )
        serializer.instance = reservation


@extend_schema(
    tags=['reservations'],
    summary='Visualizar reservas em formato de calendário',
    parameters=[
        OpenApiParameter(
            name='start_date',
            description='Data inicial (YYYY-MM-DD)',
            required=True,
            type=OpenApiTypes.DATE,
            location=OpenApiParameter.QUERY
        ),
        OpenApiParameter(
            name='end_date',
            description='Data final (YYYY-MM-DD)',
            required=True,
            type=OpenApiTypes.DATE,
            location=OpenApiParameter.QUERY
        ),
        OpenApiParameter(
            name='venue_id',
            description='ID do local para filtrar',
            required=False,
            type=OpenApiTypes.UUID,
            location=OpenApiParameter.QUERY
        ),
        OpenApiParameter(
            name='user_id',
            description='ID do usuário para filtrar',
            required=False,
            type=OpenApiTypes.UUID,
            location=OpenApiParameter.QUERY
        )
    ],
        responses={
        200: OpenApiResponse(
            description='Calendário de reservas agrupado por data e hora',
            response=dict,
            examples=[
                OpenApiExample(
                    name='Exemplo de Retorno do Calendário',
                    summary='Calendário com 1 dia e 2 horários',
                    description='Retorna um dicionário onde a chave primária é a data (YYYY-MM-DD), a secundária é a hora (HH:MM), contendo uma lista de reservas.',
                    value={
                        "2026-12-25": {  # Usar valores reais deixa a doc mais clara
                            "08:00": [
                                {
                                    "id": "UUID",
                                    "title": "Treino Basquete",
                                    "start_time": "08:00:00",
                                    "end_time": "09:00:00",
                                    "status": "SCHEDULED",
                                    "user": {
                                        "id": "UUID",
                                        "name": "Responsável pela reserva"
                                    },
                                    "venue": {
                                        "id": "UUID",
                                        "name": "Quadra 1",
                                        "icon": "@"
                                    },
                                    "class": {
                                        "id": "UUID",
                                        "name": "CLASS"
                                    }
                                }
                            ],
                            "10:00": [  # Chave diferente para não sobrescrever a anterior
                                {
                                    "id": "UUID",
                                    "title": "Treino Futsal",
                                    "start_time": "10:00:00",
                                    "end_time": "11:00:00",
                                    "status": "SCHEDULED",
                                    "user": {
                                        "id": "UUID",
                                        "name": "Responsável pela reserva"
                                    },
                                    "venue": {
                                        "id": "UUID",
                                        "name": "Quadra 2",
                                        "icon": "$"
                                    },
                                    "class": {
                                        "id": "UUID",
                                        "name": "CLASS"
                                    }
                                }
                            ]
                        }
                    }
                )
            ]
        ),
        # Apenas UMA chave 400 contendo a lista com todos os exemplos
        400: OpenApiResponse(
            description='Erro de validação nos parâmetros',
            response=dict,
            examples=[
                OpenApiExample(
                    name='Erro de Formato',
                    value={'detail': 'Formato inválido. Use YYYY-MM-DD.'}
                ),
                OpenApiExample(
                    name='Erro de Intervalo de Datas',
                    value={'detail': 'start_date deve ser menor ou igual a end_date.'}
                )
            ]
        )
    }
)
class ReservationCalendarView(APIView):

    permission_classes = [IsAuthenticated & (IsAdmin | IsTeacher | IsDirector | IsSupport)]

    def get(self, request):
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        venue_id = request.query_params.get('venue_id')
        user_id = request.query_params.get('user_id')

        if not start_date or not end_date:
            return Response(
                {'detail': 'start_date e end_date são obrigatórios.'},
                status=400
            )

        if not is_valid_date_range(start_date, end_date):
            return Response(
                {'detail': 'start_date deve ser menor ou igual a end_date.'},
                status=400
            )

        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'detail': 'Formato inválido. Use YYYY-MM-DD.'},
                status=400
            )

        queryset = Reservation.objects.filter(
            reservation_date__range=[start_date, end_date]
        ).select_related(
            'user',
            'venue',
            'class_obj'
        )

        # filtros opcionais
        if venue_id:
            queryset = queryset.filter(venue_id=venue_id)

        if user_id:
            queryset = queryset.filter(user_id=user_id)

        queryset = queryset.order_by('reservation_date', 'start_time')

        # estrutura agrupada
        calendar = defaultdict(lambda: defaultdict(list))

        for r in queryset:

            day = r.reservation_date.strftime('%Y-%m-%d')
            hour = r.start_time.strftime('%H:%M')

            calendar[day][hour].append({
                'id': str(r.id),
                'title': r.title,
                'start_time': r.start_time,
                'end_time': r.end_time,
                'status': r.status,

                'user': {
                    'id': str(r.user.id),
                    'name': r.user.name
                },

                'venue': {
                    'id': str(r.venue.id),
                    'name': r.venue.name,
                    'icon': r.venue.icon
                },

                'class': {
                    'id': str(r.class_obj.id),
                    'name': r.class_obj.acronym_and_year
                } if r.class_obj else None
            })

        return Response(dict(calendar))


class CancelReservationView(APIView):

    permission_classes = [IsAuthenticated & (IsAdmin | IsTeacher | IsDirector | IsSupport)]

    def post(self, request, pk):
        try:
            reservation = (
                Reservation.objects
                .select_related('venue', 'user')
                .get(id=pk)
            )
        except Reservation.DoesNotExist:
            return Response(
                {'detail': 'Reserva não encontrada'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Permission: owner OR ADMIN/DIRECTOR/SUPPORT
        is_owner = reservation.user_id == request.user.id
        can_cancel_any = request.user.role in ('ADMIN', 'DIRECTOR', 'SUPPORT')

        if not is_owner and not can_cancel_any:
            return Response(
                {'detail': 'Você não tem permissão para cancelar esta reserva.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            cancel_reservation(reservation, request.user, reason='MANUAL')
        except ValidationError as exc:
            return Response(
                {'detail': _extract_error_message(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response({'detail': 'Reserva cancelada com sucesso.'})


@extend_schema(
    tags=['reservations'],
    summary='Cancela uma série de reservas a partir de uma data',
    request=CancelSeriesSerializer,
)
class CancelSeriesView(APIView):

    permission_classes = [IsAuthenticated & (IsAdmin | IsDirector | IsTeacher)]

    def post(self, request):
        serializer = CancelSeriesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        recurrence_group = data['recurrence_group']
        from_date = data['from_date']

        # Verifica existência do grupo
        first = Reservation.objects.filter(
            recurrence_group=recurrence_group,
        ).first()

        if not first:
            return Response(
                {'detail': 'Grupo de reservas não encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # TEACHER só pode cancelar suas próprias séries
        if request.user.role == 'TEACHER':
            if first.user_id != request.user.id:
                return Response(
                    {'detail': 'Você só pode cancelar suas próprias séries.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        result = cancel_series(recurrence_group, from_date, request.user)
        return Response(result, status=status.HTTP_200_OK)


@extend_schema(
    tags=['reservations'],
    summary='Gera reservas em lote a partir de uma turma',
    request=BulkReservationCreateSerializer,
)
class BulkReservationCreateView(APIView):

    permission_classes = [IsAuthenticated & (IsAdmin | IsDirector | IsTeacher)]

    def post(self, request):
        serializer = BulkReservationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Resolve class
        try:
            class_obj = Class.objects.get(id=data['class_id'])
        except Class.DoesNotExist:
            return Response(
                {'detail': 'Turma não encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Resolve venue
        try:
            venue = Venue.objects.get(id=data['venue_id'])
        except Venue.DoesNotExist:
            return Response(
                {'detail': 'Local não encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Resolve target user
        target_user_id = data.get('user_id')
        if target_user_id and str(target_user_id) != str(request.user.id):
            # Só ADMIN/DIRECTOR podem criar em lote para outra pessoa
            if request.user.role not in ('ADMIN', 'DIRECTOR'):
                return Response(
                    {'detail': 'Você só pode gerar reservas em lote para si mesmo.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        if target_user_id:
            try:
                target_user = User.objects.get(id=target_user_id)
            except User.DoesNotExist:
                return Response(
                    {'detail': 'Usuário não encontrado.'},
                    status=status.HTTP_404_NOT_FOUND,
                )
        else:
            target_user = request.user

        try:
            result = bulk_create_reservations(
                class_obj=class_obj,
                venue=venue,
                start_date=data['start_date'],
                end_date=data['end_date'],
                acting_user=request.user,
                target_user=target_user,
            )
        except ValidationError as exc:
            return Response(
                {'detail': _extract_error_message(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(result, status=status.HTTP_201_CREATED)


class MyCalendarIcsView(APIView):
    """
    Exporta a agenda do usuário autenticado em .ics (nível 1).

    - Retorna Content-Type: text/calendar; charset=utf-8
    - Filename: quadratech-calendar.ics
    - Exclui reservas CANCELED
    - Ordenado por data/hora

    Ref: RF-RES-20, CA-RES-13.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        reservations = (
            Reservation.objects
            .filter(user=request.user)
            .exclude(status=Reservation.StatusChoices.CANCELED)
            .select_related('venue', 'class_obj')
            .order_by('reservation_date', 'start_time')
        )

        ics_content = generate_ics(
            reservations,
            cal_name=f'QuadraTech - {request.user.name}',
        )

        response = HttpResponse(
            ics_content,
            content_type='text/calendar; charset=utf-8',
        )
        response['Content-Disposition'] = (
            'attachment; filename="quadratech-calendar.ics"'
        )
        return response


class CalendarTokenManageView(APIView):
    """
    Gerencia o token webcal do usuário autenticado.

    - GET: retorna status do token ativo (ou 404 se não houver)
    - POST: cria novo token (revoga o anterior se existir)
    - DELETE: revoga o token ativo

    Ref: RF-RES-21.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        token = CalendarSubscriptionToken.objects.filter(
            user=request.user, is_active=True,
        ).first()
        if not token:
            return Response(
                {'detail': 'Nenhum token ativo. Crie um via POST.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(CalendarTokenSerializer(token).data)

    def post(self, request):
        token = generate_calendar_token(request.user)
        data = CalendarTokenSerializer(token).data
        data['token'] = token.token  # expõe token só na criação
        return Response(data, status=status.HTTP_201_CREATED)

    def delete(self, request):
        revoked = revoke_calendar_token(request.user)
        if not revoked:
            return Response(
                {'detail': 'Nenhum token ativo para revogar.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class PublicCalendarIcsView(APIView):
    """
    Endpoint público (token-based) para assinatura webcal.

    - Sem autenticação
    - Token opaco identifica o usuário
    - Atualiza last_accessed_at
    - Exclui reservas CANCELED
    - Retorna text/calendar

    Ref: RF-RES-21, RN-31, CA-RES-14.
    """
    permission_classes = []
    authentication_classes = []

    def get(self, request, token):
        try:
            cal_token = CalendarSubscriptionToken.objects.select_related(
                'user'
            ).get(token=token, is_active=True)
        except CalendarSubscriptionToken.DoesNotExist:
            return Response(
                {'detail': 'Token inválido ou revogado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Atualiza last_accessed_at
        cal_token.last_accessed_at = timezone.now()
        cal_token.save(update_fields=['last_accessed_at'])

        reservations = (
            Reservation.objects
            .filter(user=cal_token.user)
            .exclude(status=Reservation.StatusChoices.CANCELED)
            .select_related('venue', 'class_obj')
            .order_by('reservation_date', 'start_time')
        )

        ics_content = generate_ics(
            reservations,
            cal_name=f'QuadraTech - {cal_token.user.name}',
        )

        response = HttpResponse(
            ics_content,
            content_type='text/calendar; charset=utf-8',
        )
        response['Content-Disposition'] = 'inline'
        return response


class EarlyReturnConfirmView(APIView):
    """
    Confirma devolução antecipada de materiais.

    Ref: RF-RES-17.

    Permissão: owner OR ADMIN/DIRECTOR/SUPPORT.
    """
    permission_classes = [
        IsAuthenticated & (IsAdmin | IsDirector | IsTeacher | IsSupport)
    ]

    def post(self, request, pk):
        try:
            reservation = Reservation.objects.select_related(
                'user', 'venue'
            ).get(id=pk)
        except Reservation.DoesNotExist:
            return Response(
                {'detail': 'Reserva não encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        is_owner = reservation.user_id == request.user.id
        can_any = request.user.role in ('ADMIN', 'DIRECTOR', 'SUPPORT')
        if not is_owner and not can_any:
            return Response(
                {'detail': 'Você não tem permissão para confirmar '
                           'devolução desta reserva.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            confirm_early_return(reservation, request.user)
        except ValidationError as exc:
            return Response(
                {'detail': _extract_error_message(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response({
            'detail': 'Devolução confirmada com sucesso.',
        }, status=status.HTTP_200_OK)


class ReportLossView(APIView):
    """
    Reporta perda/avaria de material de uma reserva.

    Ref: RF-RES-18, RN-24.
    """
    permission_classes = [
        IsAuthenticated & (IsAdmin | IsDirector | IsTeacher | IsSupport)
    ]

    def post(self, request, pk):
        serializer = ReportLossSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            reservation = Reservation.objects.select_related(
                'user', 'venue'
            ).get(id=pk)
        except Reservation.DoesNotExist:
            return Response(
                {'detail': 'Reserva não encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        is_owner = reservation.user_id == request.user.id
        can_any = request.user.role in ('ADMIN', 'DIRECTOR', 'SUPPORT')
        if not is_owner and not can_any:
            return Response(
                {'detail': 'Você não tem permissão para reportar '
                           'perda nesta reserva.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            rm, qty = report_material_loss(
                reservation=reservation,
                material_id=data['material_id'],
                quantity=data['quantity'],
                return_status=data['return_status'],
                user=request.user,
                notes=data.get('notes', ''),
            )
        except ValidationError as exc:
            return Response(
                {'detail': _extract_error_message(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response({
            'detail': f'{data["return_status"]} de {qty} registrado(s).',
            'material_id': str(data['material_id']),
            'quantity': qty,
            'return_status': data['return_status'],
        }, status=status.HTTP_200_OK)
