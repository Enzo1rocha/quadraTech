from django.core.exceptions import ValidationError


def validate_venue_status(venue):
    if not venue.is_active:
        raise ValidationError('Esta quadra está desativada.')

    if venue.venue_status.name != 'OPERATIONAL':
        raise ValidationError(
            'Esta quadra não está disponível para reservas.'
        )
