from django.db import models
from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
import uuid
from .managers import UserManager

# Create your models here.

class UserRoles(models.TextChoices):
    ADMIN = 'ADMIN', 'Administrador'
    DIRECTOR = 'DIRECTOR', 'Diretoria'
    TEACHER = 'TEACHER', 'Professor'
    SUPPORT = 'SUPPORT', 'Suporte'

class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    telephone = models.CharField(max_length=20, unique=True)

    role = models.CharField(
    max_length=20,
    choices=UserRoles.choices,
    default=UserRoles.TEACHER
    )
    position = models.CharField(max_length=100)

    profile_image_url = models.URLField(blank=True, null=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']

    def __str__(self):
        return self.email

class PasswordResetToken(models.Model):
    """
    Token de recuperação de senha.

    O token em plaintext é gerado no request e enviado por e-mail.
    Só o hash SHA-256 é armazenado — se o banco vazar, os tokens
    não são utilizáveis.

    Uso único (used_at), expiração padrão de 1 hora.
    Ao gerar novo token, tokens anteriores não usados do mesmo
    usuário são marcados como usados.

    Ref: RF-AUTH-07, RN-30.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='password_reset_tokens',
    )
    token_hash = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
    )
    expires_at = models.DateTimeField(db_index=True)
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'used_at']),
        ]

    def __str__(self):
        return f'{self.user.email} — expira {self.expires_at}'

    @property
    def is_expired(self):
        from django.utils import timezone
        return timezone.now() >= self.expires_at

    @property
    def is_used(self):
        return self.used_at is not None

    @property
    def is_valid(self):
        return not (self.is_expired or self.is_used)
