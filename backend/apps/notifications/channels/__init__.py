from .base import BaseChannel, SendResult
from .email import EmailChannel
from .sms import SMSChannel
from .whatsapp import WhatsAppChannel

# Registro de canais disponíveis.
# Adicionar um novo canal = criar o módulo + incluir aqui.
CHANNELS: dict[str, BaseChannel] = {
    'EMAIL': EmailChannel(),
    'SMS': SMSChannel(),
    'WHATSAPP': WhatsAppChannel(),
}


def get_channel(name: str) -> BaseChannel:
    """Retorna a instância do canal pelo nome. Lança ValueError se desconhecido."""
    try:
        return CHANNELS[name]
    except KeyError:
        raise ValueError(f'Canal desconhecido: {name!r}')