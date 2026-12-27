from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.utils.html import strip_tags

from .base import BaseChannel, SendResult


class EmailChannel(BaseChannel):
    """
    Canal de envio por e-mail via SMTP (Django EmailBackend).

    Usa EmailMultiAlternatives: envia HTML com fallback plain-text.
    Se body_text não for informado, deriva do body_html via strip_tags.

    Em dev, o backend configurado é o Mailpit (SMTP local, captura tudo).
    Em testes, é locmem (guarda em mail.outbox).

    Ref: RF-NTF-01, RF-NTF-05, RF-NTF-06.
    """

    name = 'EMAIL'

    def send(
        self,
        *,
        recipient: str,
        subject: str,
        body_html: str,
        body_text: str = '',
    ) -> SendResult:
        fallback_text = body_text or strip_tags(body_html)

        message = EmailMultiAlternatives(
            subject=subject,
            body=fallback_text,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
        )
        message.attach_alternative(body_html, 'text/html')

        try:
            sent = message.send(fail_silently=False)
        except Exception as exc:  # SMTPException, ConnectionError, etc.
            return SendResult(ok=False, error=str(exc))

        if sent != 1:
            return SendResult(
                ok=False,
                error=f'Envio retornou {sent} mensagens (esperado 1).',
            )

        return SendResult(ok=True)
