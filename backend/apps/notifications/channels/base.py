from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class SendResult:
    """
    Resultado de uma tentativa de envio.

    - ok=True → mensagem entregue ao provedor
    - ok=False → falha; `error` descreve o motivo
    """
    ok: bool
    error: str = ''


class BaseChannel(ABC):
    """
    Interface base de canais de notificação.

    Cada canal concreto deve:
    - Definir `name` (bate com NotificationLog.Channel)
    - Implementar `send()`

    Contrato de `send()`:
    - Recebe keyword-only: recipient, subject, body_html, body_text (opcional)
    - Retorna SendResult
    - Não deve levantar exceção — capturar internamente e devolver ok=False
    """

    name: str = ''

    @abstractmethod
    def send(
        self,
        *,
        recipient: str,
        subject: str,
        body_html: str,
        body_text: str = '',
    ) -> SendResult:
        """Envia a notificação. Retorna SendResult; nunca lança."""
