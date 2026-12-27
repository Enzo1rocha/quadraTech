from django.test import TestCase

from apps.notifications.channels import CHANNELS, get_channel
from apps.notifications.channels.base import BaseChannel, SendResult


class ChannelRegistryTests(TestCase):

    def test_all_channels_registered(self):
        self.assertEqual(set(CHANNELS.keys()), {'EMAIL', 'SMS', 'WHATSAPP'})

    def test_get_channel_returns_instance(self):
        for name in ('EMAIL', 'SMS', 'WHATSAPP'):
            ch = get_channel(name)
            self.assertIsInstance(ch, BaseChannel)
            self.assertEqual(ch.name, name)

    def test_get_channel_unknown_raises(self):
        with self.assertRaises(ValueError):
            get_channel('PIGEON')


class SMSChannelTests(TestCase):

    def test_send_returns_not_implemented(self):
        result = get_channel('SMS').send(
            recipient='+5511999999999',
            subject='Oi',
            body_html='<p>Oi</p>',
        )
        self.assertFalse(result.ok)
        self.assertIn('não implementado', result.error.lower())


class WhatsAppChannelTests(TestCase):

    def test_send_returns_not_implemented(self):
        result = get_channel('WHATSAPP').send(
            recipient='+5511999999999',
            subject='Oi',
            body_html='<p>Oi</p>',
        )
        self.assertFalse(result.ok)
        self.assertIn('não implementado', result.error.lower())


class SendResultTests(TestCase):

    def test_ok_defaults(self):
        r = SendResult(ok=True)
        self.assertTrue(r.ok)
        self.assertEqual(r.error, '')

    def test_failure_carries_error(self):
        r = SendResult(ok=False, error='boom')
        self.assertFalse(r.ok)
        self.assertEqual(r.error, 'boom')
