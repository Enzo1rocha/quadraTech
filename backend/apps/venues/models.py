from django.db import models
import uuid


class VenueType(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class VenueStatus(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    OPERATIONAL = 'OPERATIONAL'
    MAINTENANCE = 'MAINTENANCE'
    BLOCKED = 'BLOCKED'

    STATUS_CHOICES = (
        (OPERATIONAL, 'Operacional'),
        (MAINTENANCE, 'Em manutenção'),
        (BLOCKED, 'Bloqueada'),
    )

    name = models.CharField(max_length=20, choices=STATUS_CHOICES, default=OPERATIONAL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Venue(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    icon = models.CharField(max_length=10)

    venue_type = models.ForeignKey(
        VenueType,
        on_delete=models.PROTECT,
        related_name='venues',
    )
    venue_status = models.ForeignKey(
        VenueStatus,
        on_delete=models.PROTECT,
        related_name='venues',
    )

    # Soft delete (SRS RN-18). Default True.
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['is_active'], name='venue_is_active_idx'),
        ]

    def __str__(self):
        return self.name

    @property
    def is_reservable(self):
        """
        Um local é reservável se está ativo E operacional.

        Ref: RF-VEN-08, RN-03.
        """
        return self.is_active and self.venue_status.name == 'OPERATIONAL'
