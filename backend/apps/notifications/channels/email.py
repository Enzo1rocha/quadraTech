from .base import BaseChannel, SendResult


class EmailChannel(BaseChannel):
    name = 'EMAIL'

    def send(
        self,
        *,
        recipient: str,
        subject: str,
        body_html: str,
        body_text: str = '',
    ) -> SendResult:
        return SendResult(ok=False, error='EmailChannel ainda não implementado.')