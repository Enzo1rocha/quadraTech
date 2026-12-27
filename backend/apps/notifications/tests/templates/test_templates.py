from django.template.loader import render_to_string
from django.template import Context, Template
from django.test import TestCase

from apps.notifications.templates_registry import TEMPLATES


class TemplatesRegistryTests(TestCase):

    def test_all_expected_templates_present(self):
        expected = {
            'new_user',
            'password_reset',
            'reservation_created',
            'reservation_canceled',
            'maintenance',
        }
        self.assertTrue(expected.issubset(TEMPLATES.keys()))

    def test_every_template_has_subject_and_html(self):
        for name, spec in TEMPLATES.items():
            self.assertIn('subject', spec, f'{name} sem subject')
            self.assertIn('html', spec, f'{name} sem html')
            self.assertTrue(spec['subject'].strip(), f'{name} subject vazio')
            self.assertTrue(spec['html'].strip(), f'{name} html vazio')


class TemplatesRenderTests(TestCase):
    """Cada template deve renderizar com o contexto esperado, sem erros."""

    def test_new_user_renders(self):
        html = render_to_string('emails/new_user.html', {
            'name': 'João Silva',
            'email': 'joao@test.com',
            'password': 'senha123',
            'login_url': 'http://localhost:5173/',
        })
        self.assertIn('João Silva', html)
        self.assertIn('joao@test.com', html)
        self.assertIn('senha123', html)
        self.assertIn('QuadraTech', html)

    def test_password_reset_renders(self):
        html = render_to_string('emails/password_reset.html', {
            'name': 'João',
            'reset_url': 'http://localhost:5173/reset?token=abc',
            'expires_hours': 1,
        })
        self.assertIn('Recuperação de senha', html)
        self.assertIn('http://localhost:5173/reset?token=abc', html)
        self.assertIn('1 hora', html)

    def test_reservation_created_renders_without_class(self):
        html = render_to_string('emails/reservation_created.html', {
            'name': 'João',
            'venue_name': 'Quadra 1',
            'date': '2026-01-15',
            'start_time': '14:00',
            'end_time': '15:30',
            'class_name': '',
        })
        self.assertIn('Quadra 1', html)
        self.assertIn('2026-01-15', html)
        self.assertIn('14:00', html)
        self.assertIn('15:30', html)
        # Sem turma → não deve renderizar bloco de turma
        self.assertNotIn('Turma:', html)

    def test_reservation_created_renders_with_class(self):
        html = render_to_string('emails/reservation_created.html', {
            'name': 'João',
            'venue_name': 'Quadra 1',
            'date': '2026-01-15',
            'start_time': '14:00',
            'end_time': '15:30',
            'class_name': 'Futsal - 3º Ano',
        })
        self.assertIn('Futsal - 3º Ano', html)
        self.assertIn('Turma:', html)

    def test_reservation_canceled_renders_with_and_without_reason(self):
        html_with = render_to_string('emails/reservation_canceled.html', {
            'name': 'João',
            'venue_name': 'Quadra 2',
            'date': '2026-01-15',
            'reason': 'Local em manutenção',
        })
        self.assertIn('Local em manutenção', html_with)

        html_without = render_to_string('emails/reservation_canceled.html', {
            'name': 'João',
            'venue_name': 'Quadra 2',
            'date': '2026-01-15',
            'reason': '',
        })
        self.assertNotIn('Motivo:', html_without)

    def test_maintenance_renders(self):
        html = render_to_string('emails/maintenance.html', {
            'name': 'João',
            'venue_name': 'Ginásio Coberto',
            'message': 'Rede rompida, previsão de 3 dias.',
        })
        self.assertIn('Ginásio Coberto', html)
        self.assertIn('Rede rompida', html)


class SubjectTemplateRenderingTests(TestCase):
    """Subjects podem conter {{ var }} — devem renderizar sem auto-escape."""

    def test_static_subject_passes_through(self):
        spec = TEMPLATES['password_reset']
        result = Template(spec['subject']).render(Context({})).strip()
        self.assertEqual(result, 'Recuperação de senha - QuadraTech')

    def test_dynamic_subject_with_venue_name(self):
        spec = TEMPLATES['reservation_created']
        result = Template(spec['subject']).render(
            Context({'venue_name': 'Quadra 1'}, autoescape=False)
        ).strip()
        self.assertEqual(result, 'Reserva criada: Quadra 1')

    def test_dynamic_subject_does_not_escape(self):
        spec = TEMPLATES['maintenance']
        result = Template(spec['subject']).render(
            Context({'venue_name': 'Quadra <1> & 2'}, autoescape=False)
        ).strip()
        self.assertEqual(result, 'Local em manutenção: Quadra <1> & 2')
