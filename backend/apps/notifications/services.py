from django.template import Context, Template
from django.template.loader import render_to_string

from .channels import get_channel
from .models import NotificationLog
from .templates_registry import TEMPLATES


def _render_subject(subject_template: str, context: dict) -> str:
    """Renderiza o subject como template Django (autoescape=False)."""
    return Template(subject_template).render(
        Context(context, autoescape=False)
    ).strip()


def notify(
    *,
    channel: str,
    recipient: str,
    template: str,
    context: dict | None = None,
) -> NotificationLog:
    """
    Envia uma notificação e registra o resultado em NotificationLog.

    Args:
        channel: nome do canal ('EMAIL', 'SMS', 'WHATSAPP')
        recipient: destinatário (e-mail, telefone, etc.)
        template: nome do template em templates_registry.TEMPLATES
        context: dict de variáveis para o template

    Returns:
        NotificationLog criado (status SENT, FAILED ou SKIPPED).

    Nunca levanta exceção — todos os erros são capturados e
    registrados no log.

    Refs: RF-NTF-02 (camada plugável), RF-NTF-03 (log), RF-NTF-04 (templates).
    """
    context = context or {}
    metadata = {'context_keys': sorted(context.keys())}

    # 1. Resolve template
    try:
        spec = TEMPLATES[template]
    except KeyError:
        return NotificationLog.objects.create(
            channel=channel,
            recipient=recipient,
            template=template,
            status=NotificationLog.Status.SKIPPED,
            error=f'Template desconhecido: {template!r}',
            metadata=metadata,
        )

    # 2. Renderiza subject + html
    try:
        subject = _render_subject(spec['subject'], context)
        body_html = render_to_string(spec['html'], context)
    except Exception as exc:
        return NotificationLog.objects.create(
            channel=channel,
            recipient=recipient,
            template=template,
            status=NotificationLog.Status.FAILED,
            error=f'Erro ao renderizar template: {exc}',
            metadata=metadata,
        )

    # 3. Resolve canal
    try:
        channel_impl = get_channel(channel)
    except ValueError as exc:
        return NotificationLog.objects.create(
            channel=channel,
            recipient=recipient,
            template=template,
            status=NotificationLog.Status.SKIPPED,
            error=str(exc),
            metadata=metadata,
        )

    # 4. Envia
    result = channel_impl.send(
        recipient=recipient,
        subject=subject,
        body_html=body_html,
    )

    if not result.ok:
        return NotificationLog.objects.create(
            channel=channel,
            recipient=recipient,
            template=template,
            status=NotificationLog.Status.FAILED,
            error=result.error or 'Erro desconhecido no envio.',
            metadata=metadata,
        )

    return NotificationLog.objects.create(
        channel=channel,
        recipient=recipient,
        template=template,
        status=NotificationLog.Status.SENT,
        metadata=metadata,
    )
