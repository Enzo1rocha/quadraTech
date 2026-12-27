from django.core import mail
from django.test import TestCase

from apps.notifications.models import NotificationLog
from apps.notifications.services import notify


class NotifySuccessTests(TestCase):

    def setUp(self):
        mail.outbox = []

    def test_email_sent_and_logged(self):
        log = notify(
            channel='EMAIL',
            recipient='user@test.com',
            template='password_reset',
            context={
                'name': 'João',
                'reset_url': 'http://localhost:5173/reset?token=abc',
                'expires_hours': 1,
            },
        )
        self.assertEqual(log.status, NotificationLog.Status.SENT)
        self.assertEqual(log.channel, 'EMAIL')
        self.assertEqual(log.recipient, 'user@test.com')
        self.assertEqual(log.template, 'password_reset')
        self.assertEqual(len(mail.outbox), 1)

    def test_email_renders_template_content(self):
        notify(
            channel='EMAIL',
            recipient='user@test.com',
            template='new_user',
            context={
                'name': 'Maria',
                'email': 'maria@test.com',
                'password': 'temp123',
                'login_url': 'http://localhost:5173/',
            },
        )
        msg = mail.outbox[0]
        html_alt = [a for a in msg.alternatives if a[1] == 'text/html'][0][0]
        self.assertIn('Maria', html_alt)
        self.assertIn('maria@test.com', html_alt)
        self.assertIn('temp123', html_alt)

    def test_subject_with_venue_name_renders(self):
        notify(
            channel='EMAIL',
            recipient='user@test.com',
            template='reservation_created',
            context={
                'name': 'João',
                'venue_name': 'Quadra 2',
                'date': '2026-01-15',
                'start_time': '14:00',
                'end_time': '15:30',
                'class_name': '',
            },
        )
        self.assertEqual(mail.outbox[0].subject, 'Reserva criada: Quadra 2')

    def test_metadata_records_context_keys(self):
        log = notify(
            channel='EMAIL',
            recipient='user@test.com',
            template='password_reset',
            context={
                'name': 'João',
                'reset_url': 'http://example.com/r',
                'expires_hours': 1,
            },
        )
        self.assertEqual(
            log.metadata['context_keys'],
            ['expires_hours', 'name', 'reset_url'],
        )


class NotifyFailureTests(TestCase):

    def test_unknown_template_returns_skipped(self):
        log = notify(
            channel='EMAIL',
            recipient='user@test.com',
            template='nao_existe',
            context={},
        )
        self.assertEqual(log.status, NotificationLog.Status.SKIPPED)
        self.assertIn('Template desconhecido', log.error)

    def test_unknown_channel_returns_skipped(self):
        log = notify(
            channel='PIGEON',
            recipient='user@test.com',
            template='password_reset',
            context={
                'name': 'João',
                'reset_url': 'http://x.com',
                'expires_hours': 1,
            },
        )
        self.assertEqual(log.status, NotificationLog.Status.SKIPPED)
        self.assertIn('Canal desconhecido', log.error)

    def test_sms_stub_returns_failed(self):
        log = notify(
            channel='SMS',
            recipient='+5511999999999',
            template='password_reset',
            context={
                'name': 'João',
                'reset_url': 'http://x.com',
                'expires_hours': 1,
            },
        )
        self.assertEqual(log.status, NotificationLog.Status.FAILED)
        self.assertIn('não implementado', log.error.lower())

    def test_template_rendering_error_returns_failed(self):
        """Contexto faltando variável obrigatória não deve explodir."""
        # Django renderiza {{ missing }} como string vazia — não levanta.
        # Forçar erro: template que usa filtro inexistente
        # (não acontece nos templates reais; simulamos com patch)
        from unittest.mock import patch

        with patch(
            'apps.notifications.services.render_to_string',
            side_effect=Exception('boom'),
        ):
            log = notify(
                channel='EMAIL',
                recipient='user@test.com',
                template='password_reset',
                context={
                    'name': 'João',
                    'reset_url': 'http://x.com',
                    'expires_hours': 1,
                },
            )
        self.assertEqual(log.status, NotificationLog.Status.FAILED)
        self.assertIn('Erro ao renderizar', log.error)


class NotifyIntegrationTests(TestCase):
    """Fluxos completos — o que acontece na prática."""

    def setUp(self):
        mail.outbox = []

    def test_full_flow_password_reset(self):
        log = notify(
            channel='EMAIL',
            recipient='joao@test.com',
            template='password_reset',
            context={
                'name': 'João',
                'reset_url': 'http://localhost:5173/reset/abc',
                'expires_hours': 2,
            },
        )
        # Log
        self.assertEqual(NotificationLog.objects.count(), 1)
        self.assertEqual(log.status, 'SENT')
        # Email realmente saiu
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['joao@test.com'])
        self.assertIn('2 hora', mail.outbox[0].alternatives[0][0])
