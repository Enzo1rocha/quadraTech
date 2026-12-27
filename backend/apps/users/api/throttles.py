from rest_framework.throttling import SimpleRateThrottle
from django.conf import settings as django_settings

class PasswordResetRequestThrottle(SimpleRateThrottle):
    """
    Rate limit de solicitações de reset por e-mail (case-insensitive).
    Evita spam e enumeração por tentativa em massa.
    """
    scope = 'password_reset_request'

    def allow_request(self, request, view):
        if getattr(django_settings, 'TESTING', False):
            return True
        return super().allow_request(request, view)

    def get_cache_key(self, request, view):
        if request.method != 'POST':
            return None
        email = ''
        if hasattr(request, 'data') and isinstance(request.data, dict):
            email = (request.data.get('email') or '').strip().lower()
        if not email:
            return None
        return self.cache_format % {
            'scope': self.scope,
            'ident': email,
        }


class PasswordResetConfirmThrottle(SimpleRateThrottle):
    """
    Rate limit de confirmações por IP.
    Evita brute-force do token.
    """
    scope = 'password_reset_confirm'

    def allow_request(self, request, view):
        if getattr(django_settings, 'TESTING', False):
            return True
        return super().allow_request(request, view)

    def get_cache_key(self, request, view):
        if request.method != 'POST':
            return None
        return self.cache_format % {
            'scope': self.scope,
            'ident': self.get_ident(request),
        }
