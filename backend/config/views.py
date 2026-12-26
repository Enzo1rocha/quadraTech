from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.db import connection
from django.core.cache import cache
from django.conf import settings


@require_GET
def health_check(request):
    """
    Health check endpoint para monitoramento e load balancers.

    Verifica:
    - Database: SELECT 1
    - Redis/cache: SET + GET
    - Retorna status global: 'ok' (200) ou 'unhealthy' (503)

    Não usa DRF — é uma view Django pura, fora do Swagger (proposital).
    """
    checks = {}
    overall = 'ok'

    # Database
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
        checks['database'] = 'ok'
    except Exception:
        checks['database'] = 'error'
        overall = 'unhealthy'

    # Redis / cache
    try:
        cache.set('health_check_ping', '1', 5)
        if cache.get('health_check_ping') == '1':
            checks['redis'] = 'ok'
        else:
            checks['redis'] = 'error'
            overall = 'unhealthy'
    except Exception:
        checks['redis'] = 'error'
        overall = 'unhealthy'

    status_code = 200 if overall == 'ok' else 503
    return JsonResponse(
        {
            'status': overall,
            'version': settings.APP_VERSION,
            'checks': checks,
        },
        status=status_code,
    )
