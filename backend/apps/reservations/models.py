import uuid
from datetime import datetime

from django.conf import settings
from django.db import models
from django.utils import timezone


class Reservation(models.Model):

    class StatusChoices(models.TextChoices):
        SCHEDULED = 'SCHEDULED', 'Agendado'
        ONGOING = 'ONGOING', 'Em Andamento'
        DONE = 'DONE', 'Concluído'
        CANCELED = 'CANCELED', 'Cancelado'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    title = models.CharField(max_length=100, null=True, blank=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reservations',
    )
    venue = models.ForeignKey(
        'venues.Venue',
        on_delete=models.PROTECT,
        related_name='reservations',
    )
    class_obj = models.ForeignKey(
        'classes.Class',
        on_delete=models.PROTECT,
        related_name='reservations',
        null=True,
        blank=True,
    )

    reservation_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()

    status = models.CharField(
        max_length=30,
        choices=StatusChoices.choices,
        default=StatusChoices.SCHEDULED,
    )

    # --- SRS v1.0 ---
    is_extra = models.BooleanField(default=False)
    justification = models.TextField(blank=True, default='')
    is_recurring = models.BooleanField(default=False)
    recurrence_group = models.UUIDField(null=True, blank=True, db_index=True)
    holiday_override = models.BooleanField(default=False)
    cancel_reason = models.CharField(max_length=40, blank=True, default='')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(
                fields=['venue', 'reservation_date', 'start_time', 'end_time'],
                name='reservation_venue_date_idx',
            ),
            models.Index(
                fields=['user', 'reservation_date'],
                name='reservation_user_date_idx',
            ),
            models.Index(
                fields=['class_obj', 'reservation_date'],
                name='reservation_class_date_idx',
            ),
            models.Index(
                fields=['status', 'reservation_date'],
                name='reservation_status_date_idx',
            ),
        ]

    def __str__(self):
        return f'{self.venue.name} - {self.reservation_date}'

    @property
    def computed_status(self):
        if self.status == self.StatusChoices.CANCELED:
            return self.StatusChoices.CANCELED

        now = timezone.localtime(timezone.now())

        start = timezone.make_aware(
            datetime.combine(self.reservation_date, self.start_time),
            timezone.get_current_timezone(),
        )

        end = timezone.make_aware(
            datetime.combine(self.reservation_date, self.end_time),
            timezone.get_current_timezone(),
        )

        if now < start:
            return self.StatusChoices.SCHEDULED

        elif start <= now < end:
            return self.StatusChoices.ONGOING

        return self.StatusChoices.DONE


class ReservationMaterial(models.Model):

    class ReturnStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pendente'
        AUTO = 'AUTO', 'Automático'
        CONFIRMED = 'CONFIRMED', 'Confirmado'
        LOST = 'LOST', 'Perdido'
        DAMAGED = 'DAMAGED', 'Danificado'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    reservation = models.ForeignKey(
        Reservation,
        on_delete=models.CASCADE,
        related_name='materials',
    )
    material = models.ForeignKey(
        'materials.Material',
        on_delete=models.PROTECT,
    )
    quantity = models.IntegerField()

    # --- SRS v1.0 ---
    return_status = models.CharField(
        max_length=20,
        choices=ReturnStatus.choices,
        default=ReturnStatus.PENDING,
    )
    returned_at = models.DateTimeField(null=True, blank=True)
    return_notes = models.TextField(blank=True, default='')

    class Meta:
        indexes = [
            models.Index(
                fields=['material', 'return_status'],
                name='resmat_material_status_idx',
            ),
        ]

    def __str__(self):
        return f'{self.material.name} ({self.quantity})'


class CalendarSubscriptionToken(models.Model):
    """
    Token opaco de assinatura webcal (nível 2).

    Cada usuário pode ter no máximo 1 token ativo. Ao gerar um
    novo, o anterior é revogado automaticamente.

    O token é passado na URL pública:
        GET /api/reservations/calendar/{token}.ics

    Revogação via DELETE. O endpoint público valida token e devolve
    reservas do usuário.

    Ref: RF-RES-21, RN-31, RNF-SEC-14.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='calendar_tokens',
    )
    token = models.CharField(max_length=64, unique=True, db_index=True)
    is_active = models.BooleanField(default=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    last_accessed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user'],
                condition=models.Q(is_active=True),
                name='unique_active_calendar_token_per_user',
            ),
        ]

    def __str__(self):
        return f'{self.user.email} — {"active" if self.is_active else "revoked"}'

    def revoke(self):
        from django.utils import timezone
        self.is_active = False
        self.revoked_at = timezone.now()
        self.save(update_fields=['is_active', 'revoked_at'])
