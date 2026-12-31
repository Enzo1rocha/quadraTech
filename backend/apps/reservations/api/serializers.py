from rest_framework import serializers

from apps.reservations.models import Reservation, CalendarSubscriptionToken


class ReservationMaterialSerializer(serializers.Serializer):
    material_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)


class ReservationCreateSerializer(serializers.ModelSerializer):

    materials = ReservationMaterialSerializer(many=True, required=False)

    class Meta:
        model = Reservation
        fields = [
            'id',
            'title',
            'user',
            'venue',
            'class_obj',
            'reservation_date',
            'start_time',
            'end_time',
            'is_extra',
            'justification',
            'holiday_override',
            'materials',
        ]
        read_only_fields = ['id']

    def validate(self, attrs):
        start_time = attrs.get('start_time')
        end_time = attrs.get('end_time')

        if start_time and end_time and start_time >= end_time:
            raise serializers.ValidationError({
                'end_time': 'Horário final deve ser maior que o inicial.',
            })

        class_obj = attrs.get('class_obj')
        title = attrs.get('title')
        is_extra = attrs.get('is_extra', False)
        justification = attrs.get('justification', '')

        if class_obj is None and not title:
            raise serializers.ValidationError({
                'title': 'Título é obrigatório para reserva avulsa (sem turma).',
            })

        if is_extra and class_obj is None:
            raise serializers.ValidationError({
                'is_extra': 'is_extra só faz sentido com turma (class_obj).',
            })

        if is_extra and not (justification and justification.strip()):
            raise serializers.ValidationError({
                'justification': 'Justificativa é obrigatória para reserva como exceção.',
            })

        return attrs


class BulkReservationCreateSerializer(serializers.Serializer):
    class_id = serializers.UUIDField()
    venue_id = serializers.UUIDField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    user_id = serializers.UUIDField(required=False, allow_null=True)

    def validate(self, attrs):
        if attrs['start_date'] > attrs['end_date']:
            raise serializers.ValidationError({
                'end_date': 'end_date deve ser maior ou igual a start_date.',
            })
        return attrs


class CancelSeriesSerializer(serializers.Serializer):
    recurrence_group = serializers.UUIDField()
    from_date = serializers.DateField()


class CalendarTokenSerializer(serializers.ModelSerializer):
    """
    Serializer para gerenciamento do token webcal do usuário.

    Não expõe o token em si em listagens — só o status. O token
    completo é retornado apenas na criação/rotação.
    """
    webcal_url = serializers.SerializerMethodField()
    https_url = serializers.SerializerMethodField()

    class Meta:
        model = CalendarSubscriptionToken
        fields = ['id', 'is_active', 'created_at', 'last_accessed_at',
                  'revoked_at', 'webcal_url', 'https_url']
        read_only_fields = fields

    def get_webcal_url(self, obj):
        from django.conf import settings
        base = settings.FRONTEND_URL.rstrip('/')
        # webcal:// é o esquema usado por apps de calendário
        if base.startswith('https://'):
            base = 'webcal://' + base[len('https://'):]
        elif base.startswith('http://'):
            base = 'webcal://' + base[len('http://'):]
        return f'{base}/api/reservations/calendar/{obj.token}.ics'

    def get_https_url(self, obj):
        from django.conf import settings
        return f'{settings.FRONTEND_URL.rstrip("/")}/api/reservations/calendar/{obj.token}.ics'


class CalendarTokenCreateResponseSerializer(serializers.Serializer):
    """Resposta ao criar/regenerar token — inclui o token em si."""
    id = serializers.UUIDField()
    token = serializers.CharField()
    webcal_url = serializers.CharField()
    https_url = serializers.CharField()
    created_at = serializers.DateTimeField()


class ReportLossSerializer(serializers.Serializer):
    material_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)
    return_status = serializers.ChoiceField(
        choices=['LOST', 'DAMAGED'],
    )
    notes = serializers.CharField(required=False, allow_blank=True, default='')
