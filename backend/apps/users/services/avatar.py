import io
import uuid

import boto3
from botocore.client import Config as BotoConfig
from botocore.exceptions import ClientError
from django.conf import settings
from PIL import Image, ImageOps, UnidentifiedImageError


AVATAR_SIZE = 512
AVATAR_FORMAT = 'JPEG'
AVATAR_JPEG_QUALITY = 85
AVATAR_MAX_BYTES = 2 * 1024 * 1024  # 2 MB
AVATAR_ALLOWED_FORMATS = {'JPEG', 'PNG', 'WEBP'}
AVATAR_PATH_PREFIX = 'avatars'


class AvatarValidationError(Exception):
    """Erro de validação do avatar (formato/tamanho/corrupção)."""


def _get_s3_client():
    """Cliente boto3 apontando para o MinIO (mockável nos testes)."""
    return boto3.client(
        's3',
        endpoint_url=settings.AWS_S3_ENDPOINT_URL,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        config=BotoConfig(
            signature_version='s3v4',
            s3={'addressing_style': settings.AWS_S3_ADDRESSING_STYLE},
        ),
        region_name=settings.AWS_S3_REGION_NAME,
        verify=settings.AWS_S3_VERIFY,
    )


def process_image(file) -> bytes:
    """
    Valida, redimensiona (512x512 square crop) e comprime a imagem.
    Retorna bytes em JPEG.

    Raises:
        AvatarValidationError — tamanho, formato ou arquivo corrompido

    Ref: RN-28.
    """
    size = getattr(file, 'size', None)
    if size is not None and size > AVATAR_MAX_BYTES:
        raise AvatarValidationError(
            f'Imagem maior que 2 MB (atual: {size // 1024} KB).'
        )

    # Garante leitura desde o início
    if hasattr(file, 'seek'):
        file.seek(0)

    try:
        img = Image.open(file)
        img.load()
    except UnidentifiedImageError:
        raise AvatarValidationError('Arquivo não é uma imagem válida.')
    except OSError as exc:
        raise AvatarValidationError(f'Imagem corrompida: {exc}')

    if img.format not in AVATAR_ALLOWED_FORMATS:
        raise AvatarValidationError(
            f'Formato não permitido: {img.format}. Use JPEG, PNG ou WebP.'
        )

    # Converte para RGB (JPEG não suporta RGBA/P/LA)
    if img.mode in ('RGBA', 'P', 'LA'):
        if img.mode == 'P':
            img = img.convert('RGBA')
        elif img.mode == 'LA':
            img = img.convert('RGBA')

        background = Image.new('RGB', img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[-1])
        img = background
    elif img.mode != 'RGB':
        img = img.convert('RGB')

    # Square crop + resize
    processed = ImageOps.fit(img, (AVATAR_SIZE, AVATAR_SIZE), Image.LANCZOS)

    buf = io.BytesIO()
    processed.save(
        buf,
        format=AVATAR_FORMAT,
        quality=AVATAR_JPEG_QUALITY,
        optimize=True,
    )
    return buf.getvalue()


def _build_key(user_id, ext='jpg'):
    return f'{AVATAR_PATH_PREFIX}/{user_id}/{uuid.uuid4().hex}.{ext}'


def _build_public_url(key):
    return f'{settings.MINIO_PUBLIC_URL}/{settings.AWS_STORAGE_BUCKET_NAME}/{key}'


def upload_avatar(user, file) -> str:
    """
    Processa e envia o avatar para MinIO. Retorna URL pública.

    Ref: RN-28, RN-29.
    """
    data = process_image(file)
    key = _build_key(user.id, 'jpg')

    client = _get_s3_client()
    client.put_object(
        Bucket=settings.AWS_STORAGE_BUCKET_NAME,
        Key=key,
        Body=data,
        ContentType='image/jpeg',
    )

    return _build_public_url(key)


def delete_avatar_by_url(url: str) -> bool:
    """
    Extrai a key da URL e deleta do MinIO.
    Retorna True se deletou, False se não existia ou URL inválida.

    Ref: RN-29.
    """
    if not url:
        return False

    prefix = f'{settings.MINIO_PUBLIC_URL}/{settings.AWS_STORAGE_BUCKET_NAME}/'
    if not url.startswith(prefix):
        return False

    key = url[len(prefix):]
    if not key:
        return False

    client = _get_s3_client()
    try:
        client.delete_object(
            Bucket=settings.AWS_STORAGE_BUCKET_NAME,
            Key=key,
        )
        return True
    except ClientError:
        return False
