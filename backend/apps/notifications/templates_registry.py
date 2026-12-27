"""
Registro de templates de e-mail disponíveis.

Cada template define:
- subject: string Django-template (pode conter {{ var }})
- html: path relativo a `templates/`

O `notify()` usa esse registry para resolver template → subject + body.
Ref: RF-NTF-04.
"""

TEMPLATES: dict[str, dict[str, str]] = {
    'new_user': {
        'subject': 'Bem-vindo ao QuadraTech',
        'html': 'emails/new_user.html',
    },
    'password_reset': {
        'subject': 'Recuperação de senha - QuadraTech',
        'html': 'emails/password_reset.html',
    },
    'reservation_created': {
        'subject': 'Reserva criada: {{ venue_name }}',
        'html': 'emails/reservation_created.html',
    },
    'reservation_canceled': {
        'subject': 'Reserva cancelada: {{ venue_name }}',
        'html': 'emails/reservation_canceled.html',
    },
    'maintenance': {
        'subject': 'Local em manutenção: {{ venue_name }}',
        'html': 'emails/maintenance.html',
    },
}
