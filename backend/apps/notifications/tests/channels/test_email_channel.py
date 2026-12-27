from django.core import mail
from django.test import TestCase, override_settings

from apps.notifications.channels import get_channel
from apps.notifications.channels.email import EmailChannel


class EmailChannelTests(TestCase):

    def setUp(self):
        self.channel = EmailChannel()
        mail.outbox = []

    def test_send_creates_message_in_outbox(self):
        result = self.channel.send(
            recipient='user@test.com',
            subject='Teste',
            body_html='<p>Olá</p>',
        )
        self.assertTrue(result.ok)
        self.assertEqual(len(mail.outbox), 1)

    def test_recipient_subject_from(self):
        self.channel.send(
            recipient='user@test.com',
            subject='Assunto Teste',
            body_html='<p>Olá</p>',
        )
        msg = mail.outbox[0]
        self.assertEqual(msg.to, ['user@test.com'])
        self.assertEqual(msg.subject, 'Assunto Teste')
        self.assertEqual(msg.from_email, 'QuadraTech <noreply@quadratech.local>')

    def test_has_html_alternative(self):
        self.channel.send(
            recipient='user@test.com',
            subject='Oi',
            body_html='<p><strong>Olá</strong></p>',
        )
        msg = mail.outbox[0]
        # EmailMultiAlternatives guarda alternativas como (content, mimetype)
        html_alts = [alt for alt in msg.alternatives if alt[1] == 'text/html']
        self.assertEqual(len(html_alts), 1)
        self.assertIn('<strong>Olá</strong>', html_alts[0][0])

    def test_plain_text_fallback_is_stripped_html(self):
        self.channel.send(
            recipient='user@test.com',
            subject='Oi',
            body_html='<p><strong>Olá</strong> mundo</p>',
        )
        msg = mail.outbox[0]
        # Corpo plain-text vem de strip_tags quando body_text não é informado
        self.assertIn('Olá mundo', msg.body)
        self.assertNotIn('<p>', msg.body)

    def test_plain_text_from_body_text_when_provided(self):
        self.channel.send(
            recipient='user@test.com',
            subject='Oi',
            body_html='<p>Olá</p>',
            body_text='Olá (texto puro)',
        )
        msg = mail.outbox[0]
        self.assertEqual(msg.body, 'Olá (texto puro)')

    @override_settings(DEFAULT_FROM_EMAIL='custom@quadratech.test')
    def test_custom_from_email(self):
        self.channel.send(
            recipient='user@test.com',
            subject='Oi',
            body_html='<p>Olá</p>',
        )
        self.assertEqual(mail.outbox[0].from_email, 'custom@quadratech.test')

    def test_send_failure_returns_not_ok(self):
        """
        Simula falha de envio substituindo o método `send` da mensagem
        por um que levanta exceção.
        """
        from unittest.mock import patch

        with patch(
            'apps.notifications.channels.email.EmailMultiAlternatives.send',
            side_effect=ConnectionError('SMTP down'),
        ):
            result = self.channel.send(
                recipient='user@test.com',
                subject='Oi',
                body_html='<p>Olá</p>',
            )
        self.assertFalse(result.ok)
        self.assertIn('SMTP down', result.error)

    def test_registry_returns_working_email_channel(self):
        result = get_channel('EMAIL').send(
            recipient='user@test.com',
            subject='Oi',
            body_html='<p>Olá</p>',
        )
        self.assertTrue(result.ok)
        self.assertEqual(len(mail.outbox), 1)
