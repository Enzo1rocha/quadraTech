from django.test import TestCase


class HealthCheckTests(TestCase):

    def test_health_returns_ok(self):
        response = self.client.get('/api/health/')
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(data['checks']['database'], 'ok')
        self.assertEqual(data['checks']['redis'], 'ok')
        self.assertIn('version', data)

    def test_health_only_accepts_get(self):
        response = self.client.post('/api/health/')
        self.assertEqual(response.status_code, 405)
