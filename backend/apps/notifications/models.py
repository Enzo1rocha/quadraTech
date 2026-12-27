import uuid
from django.db import models

class NotificationLog(models.Model):
    """
    Registro de cada tentativa de envio de notificação.

    Ref: RF-NTF-03, SRS seção 8.2.

    Uma linha por tentativa — o `notify()` cria uma linha
    independentemente de sucesso ou falha. Status:
    - SENT: enviado com sucesso
    - FAILED: canal lançou exceção ao enviar
    - SKIPPED: não enviado (canal não implementado, template desconhecido)
    """

    class Channel(models.TextChoices):
        EMAIL = 'EMAIL', 'E-mail'
        SMS = 'SMS', 'SMS'
        WHATSAPP = 'WHATSAPP', 'WhatsApp'

    class Status(models.TextChoices):
        SENT = 'SENT', 'Enviado'
        FAILED = 'FAILED', 'Falhou'
        SKIPPED = 'SKIPPED', 'Ignorado'

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    channel = models.CharField(
        max_length=20,
        choices=Channel.choices,
    )
    recipient = models.CharField(max_length=254)
    template = models.CharField(max_length=100)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
    )
    error = models.TextField(blank=True, default='')
    metadata = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['channel']),
            models.Index(fields=['recipient']),
            models.Index(fields=['template']),
        ]

    def __str__(self):
        return f'{self.channel} → {self.recipient} ({self.status})'
