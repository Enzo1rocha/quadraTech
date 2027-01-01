from rest_framework import serializers

from apps.venues.models import Venue, VenueStatus, VenueType


class VenueTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = VenueType
        fields = ['id', 'name', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate_name(self, value):
        qs = VenueType.objects.filter(name__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                'Já existe um tipo de local com este nome.'
            )
        return value


class VenueStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = VenueStatus
        fields = ['id', 'name', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate_name(self, value):
        qs = VenueStatus.objects.filter(name=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                'Já existe um status com este nome.'
            )
        return value


class VenueSerializer(serializers.ModelSerializer):
    venue_type_name = serializers.CharField(
        source='venue_type.name', read_only=True,
    )
    venue_status_name = serializers.CharField(
        source='venue_status.name', read_only=True,
    )

    class Meta:
        model = Venue
        fields = [
            'id',
            'name',
            'description',
            'icon',
            'venue_type',
            'venue_type_name',
            'venue_status',
            'venue_status_name',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
