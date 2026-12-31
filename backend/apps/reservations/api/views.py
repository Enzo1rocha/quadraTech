from rest_framework.generics import ListCreateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import ValidationError
from datetime import datetime
from collections import defaultdict
from apps.reservations.models import Reservation
from apps.classes.models import Class
from apps.users.models import User
from apps.venues.models import Venue
from apps.reservations.validators import is_valid_date_range
from apps.reservations.api.serializers import (
    ReservationCreateSerializer
)
from apps.reservations.utils import _extract_error_message

from apps.reservations.services import (
    create_reservation,
    cancel_reservation
)
from apps.users.permissions import (
    IsAdmin,
    IsTeacher,
    IsDirector,
    IsSupport
)
from apps.reservations.services import (
    create_reservation,
    cancel_reservation,
    bulk_create_reservations,
)
from apps.reservations.api.serializers import (
    ReservationCreateSerializer,
    BulkReservationCreateSerializer,
)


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
                }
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