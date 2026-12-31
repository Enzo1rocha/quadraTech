from rest_framework import serializers

from apps.reservations.models import Reservation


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
