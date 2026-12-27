import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.notifications.services import notify
from apps.users.models import PasswordResetToken, User


RESET_TOKEN_TTL_HOURS = 1
RESET_TOKEN_BYTES = 32


def generate_token() -> tuple[str, str]:
    """
    Gera token em plaintext + hash SHA-256.

    O plaintext vai para o e-mail; o hash fica no banco.
    """
    plain = secrets.token_urlsafe(RESET_TOKEN_BYTES)
    hashed = hashlib.sha256(plain.encode()).hexdigest()
    return plain, hashed


def request_password_reset(email: str) -> PasswordResetToken | None:
    """
    Cria um token e envia o e-mail de recuperação.

    - Se o e-mail não corresponder a usuário ativo, retorna None
      silenciosamente (anti-enumeração — o caller SEMPRE responde 200).
    - Se existir, invalida tokens anteriores não usados do mesmo
      usuário (evita múltiplos tokens ativos).
    - Envia e-mail via notify() com template 'password_reset'.

    Returns:
        PasswordResetToken criado, ou None se o e-mail não existe.
    """
    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if not user:
        return None

    plain, hashed = generate_token()
    expires_at = timezone.now() + timedelta(hours=RESET_TOKEN_TTL_HOURS)

    with transaction.atomic():
        # Invalida tokens anteriores não usados deste usuário
        PasswordResetToken.objects.filter(
            user=user,
            used_at__isnull=True,
        ).update(used_at=timezone.now())

        token = PasswordResetToken.objects.create(
            user=user,
            token_hash=hashed,
            expires_at=expires_at,
        )

    reset_url = f'{settings.FRONTEND_URL}/reset-password?token={plain}'

    notify(
        channel='EMAIL',
        recipient=user.email,
        template='password_reset',
        context={
            'name': user.name,
            'reset_url': reset_url,
            'expires_hours': RESET_TOKEN_TTL_HOURS,
        },
    )

    return token


def confirm_password_reset(token_plain: str, new_password: str) -> User:
    """
    Valida o token e define a nova senha.

    Ordem das validações:
    1. Token existe no banco (comparando hash)
    2. Não expirado
    3. Não usado
    4. Usuário ainda ativo
    5. Senha passa nos validators do Django
    6. Atualização atômica (senha + used_at)

    Raises:
        ValidationError — mensagem em pt-BR amigável

    Returns:
        User com a senha atualizada
    """
    token_hash = hashlib.sha256(token_plain.encode()).hexdigest()

    try:
        token = PasswordResetToken.objects.select_related('user').get(
            token_hash=token_hash,
        )
    except PasswordResetToken.DoesNotExist:
        raise ValidationError('Token inválido.')

    if token.is_expired:
        raise ValidationError('Token expirado. Solicite um novo.')

    if token.is_used:
        raise ValidationError('Token já foi utilizado.')

    user = token.user
    if not user.is_active:
        raise ValidationError('Usuário inativo.')

    # Validators do Django (min length, similarity, common, numeric)
    validate_password(new_password, user=user)

    with transaction.atomic():
        user.set_password(new_password)
        user.save(update_fields=['password', 'updated_at'])

        token.used_at = timezone.now()
        token.save(update_fields=['used_at'])

    return user
