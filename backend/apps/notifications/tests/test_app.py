from django.apps import apps
from django.test import TestCase


class NotificationsAppLoadsTest(TestCase):
    """Smoke test: app registrado e carregado corretamente."""

    def test_app_is_installed(self):
        self.assertTrue(apps.is_installed('apps.notifications'))

    def test_app_label(self):
        config = apps.get_app_config('notifications')
        self.assertEqual(config.name, 'apps.notifications')
        self.assertEqual(config.label, 'notifications')
        self.assertEqual(config.verbose_name, 'Notificações')
