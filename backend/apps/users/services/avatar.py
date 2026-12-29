from functools import lru_cache
import io
import logging
from typing import BinaryIO
import uuid

import boto3
from botocore.client import Config as BotoConfig
from botocore.exceptions import ClientError
from django.conf import settings
from PIL import Image, ImageOps, UnidentifiedImageError

logger = logging.getLogger(__name__)

AVATAR_SIZE = 512
AVATAR_FORMAT = 'JPEG'
AVATAR_EXT = 'jpg'
AVATAR_MIME_TYPE = 'image/jpeg'
AVATAR_JPEG_QUALITY = 85
AVATAR_MAX_BYTES = 2 * 1024 * 1024  # 2 MB
AVATAR_MAX_PIXELS = 4096 * 4096     # Limite de segurança (~16MP)
AVATAR_ALLOWED_FORMATS = {'JPEG', 'PNG', 'WEBP'}
AVATAR_PATH_PREFIX = 'avatars'

# Proteção global contra Decompression Bombs no Pillow
Image.MAX_IMAGE_PIXELS = AVATAR_MAX_PIXELS


class AvatarValidationError(Exception):
    """Erro de validação do avatar (formato/tamanho/corrupção)."""


class AvatarStorageError(Exception):
    """Erro de comunicação com o storage (MinIO/S3)."""


@lru_cache(maxsize=1)
def _get_s3_client():
    """Cliente boto3 em cache apontando para o MinIO (mockável nos testes)."""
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


def _validate_file_size(file: BinaryIO) -> None:
    """Garante que o arquivo não ultrapasse AVATAR_MAX_BYTES mesmo sem atributo .size."""
    size = getattr(file, 'size', None)
    if size is not None:
        if size > AVATAR_MAX_BYTES:
            raise AvatarValidationError(
                f'Imagem maior que 2 MB (atual: {size // 1024} KB).'
            )
        return

    if hasattr(file, 'seek'):
        file.seek(0)
    chunk = file.read(AVATAR_MAX_BYTES + 1)
    if len(chunk) > AVATAR_MAX_BYTES:
        raise AvatarValidationError('Imagem maior que 2 MB.')
    if hasattr(file, 'seek'):
        file.seek(0)


def process_image(file: BinaryIO) -> bytes:
    """
    Valida, corrige orientação, redimensiona (512x512) e comprime a imagem.
    Retorna bytes em JPEG.

    Ref: RN-28.
    """
    _validate_file_size(file)

    if hasattr(file, 'seek'):
        file.seek(0)

    try:
        with Image.open(file) as img:
            # Verifica formato antes de carregar os pixels na RAM
            if img.format not in AVATAR_ALLOWED_FORMATS:
                raise AvatarValidationError(
                    f'Formato não permitido: {img.format}. Use JPEG, PNG ou WebP.'
                )

            img.load()

            # Corrige rotação automática de fotos de celular (EXIF)
            img = ImageOps.exif_transpose(img)

            # Converte transparência para fundo branco (JPEG não suporta canal Alpha)
            if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
                rgba_img = img.convert('RGBA')
                background = Image.new('RGB', rgba_img.size, (255, 255, 255))
                background.paste(rgba_img, mask=rgba_img.split()[-1])
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')

            # Square crop + resize
            processed = ImageOps.fit(
                img,
                (AVATAR_SIZE, AVATAR_SIZE),
                method=Image.Resampling.LANCZOS,
            )

            buf = io.BytesIO()
            processed.save(
                buf,
                format=AVATAR_FORMAT,
                quality=AVATAR_JPEG_QUALITY,
                optimize=True,
            )
            return buf.getvalue()

    except UnidentifiedImageError:
        raise AvatarValidationError('Arquivo não é uma imagem válida.')
    except Image.DecompressionBombError:
        raise AvatarValidationError('Resolução da imagem excede o limite permitido.')
    except OSError as exc:
        raise AvatarValidationError(f'Imagem corrompida: {exc}')


def _build_key(user_id: int | str, ext: str = AVATAR_EXT) -> str:
    return f'{AVATAR_PATH_PREFIX}/{user_id}/{uuid.uuid4().hex}.{ext}'


def _get_bucket_base_url() -> str:
    public_url = settings.MINIO_PUBLIC_URL.rstrip('/')
    return f'{public_url}/{settings.AWS_STORAGE_BUCKET_NAME}/'


def upload_avatar(user, file: BinaryIO) -> str:
    """
    Processa e envia o avatar para MinIO. Retorna URL pública.

    Ref: RN-28, RN-29.
    """
    data = process_image(file)
    key = _build_key(user.id)

    client = _get_s3_client()
    try:
        client.put_object(
            Bucket=settings.AWS_STORAGE_BUCKET_NAME,
            Key=key,
            Body=data,
            ContentType=AVATAR_MIME_TYPE,
            CacheControl='public, max-age=31536000, immutable',
        )
    except ClientError as exc:
        logger.exception('Falha ao enviar avatar para o MinIO (user_id=%s)', user.id)
        raise AvatarStorageError('Não foi possível salvar a imagem no momento.') from exc

    return f'{_get_bucket_base_url()}{key}'


def delete_avatar_by_url(url: str) -> bool:
    """
    Extrai a key da URL e deleta do MinIO.
    Retorna True se deletou, False se não existia ou URL inválida.

    Ref: RN-29.
    """
    if not url:
        return False

    prefix = _get_bucket_base_url()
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
        logger.warning('Falha ao deletar avatar antigo no MinIO: %s', key, exc_info=True)
        return False
