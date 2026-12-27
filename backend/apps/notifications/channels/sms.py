from .base import BaseChannel, SendResult


class SMSChannel(BaseChannel):
    """
    Canal SMS (stub).

    Na v1.0 não está implementado — retorna SendResult(ok=False)
    com mensagem clara. Implementação real (Twilio/Zenvia) fica
    para versão futura.

    Ref: RF-NTF-02 (camada plugável), brainstorm (SMS/WhatsApp
    adiados para depois da v1.0).
    """

    name = 'SMS'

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
            error='Canal SMS não implementado na v1.0.',
        )
