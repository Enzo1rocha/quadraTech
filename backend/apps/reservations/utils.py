def _extract_error_message(exc):
    """Extrai mensagem legível de ValidationError/APIException."""
    if hasattr(exc, 'detail'):
        detail = exc.detail
        if isinstance(detail, str):
            return detail
        if isinstance(detail, dict):
            if 'detail' in detail:
                return str(detail['detail'])
            return '; '.join(f'{k}: {v}' for k, v in detail.items())
        if isinstance(detail, list):
            return '; '.join(str(x) for x in detail)
    return str(exc)
