import io
from unittest.mock import MagicMock, patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from apps.users.services.avatar import (
    AVATAR_SIZE,
    AvatarValidationError,
    delete_avatar_by_url,
    process_image,
    upload_avatar,
)
from apps.users.tests.base import AuthBaseTestCase


def _make_image_bytes(width=1000, height=1000, format='JPEG', mode='RGB'):
    buf = io.BytesIO()
    color = (255, 0, 0) if mode == 'RGB' else (255, 0, 0, 128)
    img = Image.new(mode, (width, height), color=color)
    img.save(buf, format=format)
    return buf.getvalue()


def _make_uploaded_image(width=1000, height=1000, format='JPEG'):
    ext = {'JPEG': 'jpg', 'PNG': 'png', 'WEBP': 'webp'}[format]
    content = _make_image_bytes(width, height, format)
    return SimpleUploadedFile(
        f'test.{ext}',
        content,
        content_type=f'image/{ext}',
    )


class ProcessImageTests(TestCase):

    def test_valid_jpeg_resized_to_512(self):
        file = _make_uploaded_image(1000, 1000, 'JPEG')
        result = process_image(file)
        img = Image.open(io.BytesIO(result))
        self.assertEqual(img.size, (AVATAR_SIZE, AVATAR_SIZE))
        self.assertEqual(img.format, 'JPEG')

    def test_non_square_image_cropped_to_square(self):
        file = _make_uploaded_image(1000, 500, 'JPEG')
        result = process_image(file)
        img = Image.open(io.BytesIO(result))
        self.assertEqual(img.size, (AVATAR_SIZE, AVATAR_SIZE))

    def test_small_image_upscaled(self):
        file = _make_uploaded_image(100, 100, 'JPEG')
        result = process_image(file)
        img = Image.open(io.BytesIO(result))
        self.assertEqual(img.size, (AVATAR_SIZE, AVATAR_SIZE))

    def test_png_accepted_and_converted_to_jpeg(self):
        file = _make_uploaded_image(500, 500, 'PNG')
        result = process_image(file)
        img = Image.open(io.BytesIO(result))
        self.assertEqual(img.format, 'JPEG')

    def test_webp_accepted_and_converted_to_jpeg(self):
        file = _make_uploaded_image(500, 500, 'WEBP')
        result = process_image(file)
        img = Image.open(io.BytesIO(result))
        self.assertEqual(img.format, 'JPEG')

    def test_rgba_png_converted_to_rgb(self):
        buf = io.BytesIO()
        img = Image.new('RGBA', (500, 500), color=(255, 0, 0, 128))
        img.save(buf, format='PNG')
        file = SimpleUploadedFile('test.png', buf.getvalue(), content_type='image/png')

        result = process_image(file)
        processed = Image.open(io.BytesIO(result))
        self.assertEqual(processed.mode, 'RGB')

    def test_invalid_file_rejected(self):
        file = SimpleUploadedFile(
            'test.txt', b'not an image', content_type='text/plain',
        )
        with self.assertRaises(AvatarValidationError):
            process_image(file)

    def test_gif_rejected(self):
        buf = io.BytesIO()
        Image.new('RGB', (100, 100)).save(buf, format='GIF')
        file = SimpleUploadedFile('test.gif', buf.getvalue(), content_type='image/gif')
        with self.assertRaises(AvatarValidationError) as ctx:
            process_image(file)
        self.assertIn('Formato não permitido', str(ctx.exception))

    def test_oversized_file_rejected(self):
        file = MagicMock()
        file.size = 3 * 1024 * 1024  # 3 MB
        with self.assertRaises(AvatarValidationError) as ctx:
            process_image(file)
        self.assertIn('2 MB', str(ctx.exception))

    def test_exactly_2mb_accepted(self):
        """Borda: exatamente 2 MB deve ser aceito (≤ limite)."""
        # Cria imagem real com 1MB de tamanho aproximado (não dá pra controlar exato)
        # Vamos testar a lógica pura via mock
        file = _make_uploaded_image(200, 200, 'JPEG')
        file.size = 2 * 1024 * 1024  # força o size
        # Não deve levantar (≤ 2 MB)
        result = process_image(file)
        self.assertIsInstance(result, bytes)


class UploadAvatarTests(AuthBaseTestCase):

    @patch('apps.users.services.avatar._get_s3_client')
    def test_upload_sends_to_minio_and_returns_url(self, mock_get_client):
        mock_s3 = MagicMock()
        mock_get_client.return_value = mock_s3

        file = _make_uploaded_image()
        url = upload_avatar(self.teacher, file)

        mock_s3.put_object.assert_called_once()
        kwargs = mock_s3.put_object.call_args.kwargs
        self.assertEqual(kwargs['Bucket'], 'quadratech')
        self.assertTrue(
            kwargs['Key'].startswith(f'avatars/{self.teacher.id}/')
        )
        self.assertEqual(kwargs['ContentType'], 'image/jpeg')
        self.assertIsInstance(kwargs['Body'], bytes)

        self.assertTrue(
            url.startswith(f'http://localhost:9000/quadratech/avatars/{self.teacher.id}/')
        )
        self.assertTrue(url.endswith('.jpg'))


class DeleteAvatarTests(TestCase):

    @patch('apps.users.services.avatar._get_s3_client')
    def test_delete_extracts_key_from_url(self, mock_get_client):
        mock_s3 = MagicMock()
        mock_get_client.return_value = mock_s3

        url = 'http://localhost:9000/quadratech/avatars/abc/def.jpg'
        result = delete_avatar_by_url(url)

        self.assertTrue(result)
        mock_s3.delete_object.assert_called_once_with(
            Bucket='quadratech',
            Key='avatars/abc/def.jpg',
        )

    def test_delete_empty_url_returns_false(self):
        self.assertFalse(delete_avatar_by_url(''))
        self.assertFalse(delete_avatar_by_url(None))

    def test_delete_wrong_prefix_returns_false(self):
        self.assertFalse(delete_avatar_by_url('https://other.com/file.jpg'))

    def test_delete_url_without_key_returns_false(self):
        self.assertFalse(
            delete_avatar_by_url('http://localhost:9000/quadratech/')
        )