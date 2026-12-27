from .base import BaseChannel, SendResult


class WhatsAppChannel(BaseChannel):
    """
    Canal WhatsApp (stub).

    Na v1.0 não está implementado. Implementação real (Meta
    Cloud API / Zenvia) fica para versão futura.
    """

    name = 'WHATSAPP'

    def send(
        self,
        *,
        recipient: str,
        subject: str,
        body_html: str,
        body_text: str = '',
    ) -> SendResult:
        return SendResult(
            ok=False,
            error='Canal WhatsApp não implementado na v1.0.',
        )
