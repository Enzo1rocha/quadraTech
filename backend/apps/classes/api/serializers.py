from rest_framework import serializers

from apps.classes.models import Class, ClassShift


class ClassShiftSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClassShift
        fields = ['id', 'name', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate_name(self, value):
        qs = ClassShift.objects.filter(name=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                'Já existe um turno com este nome.'
            )
        return value


class ClassSerializer(serializers.ModelSerializer):
    shift_name = serializers.CharField(source='shift.name', read_only=True)

    class Meta:
        model = Class
        fields = [
            'id',
            'acronym_and_year',
            'course_name',
            'number_of_students',
            'shift',
            'shift_name',
            'class_days',
            'start_time',
            'end_time',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'shift_name', 'created_at', 'updated_at']

    def validate(self, data):
        start = data.get(
            'start_time', getattr(self.instance, 'start_time', None),
        )
        end = data.get(
            'end_time', getattr(self.instance, 'end_time', None),
        )
        days = data.get(
            'class_days', getattr(self.instance, 'class_days', []),
        )
        students = data.get(
            'number_of_students',
            getattr(self.instance, 'number_of_students', 0),
        )
        shift = data.get('shift', getattr(self.instance, 'shift', None))

        if start and end and start >= end:
            raise serializers.ValidationError({
                'end_time': 'Começo deve ser antes do fim.',
            })

        if not days:
            raise serializers.ValidationError({
                'class_days': 'A turma deve ter pelo menos um dia definido.',
            })

        if students <= 0:
            raise serializers.ValidationError({
                'number_of_students': 'O número de alunos deve ser maior que 0.',
            })

        existing = Class.objects.filter(
            shift=shift,
            start_time=start,
            end_time=end,
            class_days__overlap=days,
        )
        if self.instance:
            existing = existing.exclude(id=self.instance.id)

        if existing.exists():
            raise serializers.ValidationError(
                'Já existe uma turma com esse turno, horário e dias da semana.'
            )

        return data
