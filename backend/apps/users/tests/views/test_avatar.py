import io
from unittest.mock import patch, MagicMock

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework import status

from apps.activity_logs.models import ActivityLog
from apps.users.services.avatar import AvatarValidationError
from apps.users.tests.base import AuthBaseTestCase


def _make_uploaded_image(width=1000, height=1000, format='JPEG'):
    ext = {'JPEG': 'jpg', 'PNG': 'png', 'WEBP': 'webp'}[format]
    buf = io.BytesIO()
    Image.new('RGB', (width, height), color=(255, 0, 0)).save(buf, format=format)
    return SimpleUploadedFile(
        f'test.{ext}',
        buf.getvalue(),
        content_type=f'image/{ext}',
    )


class AvatarUploadEndpointTests(AuthBaseTestCase):

    @patch('apps.users.api.views.upload_avatar')
    def test_upload_success_updates_profile(self, mock_upload):
        mock_upload.return_value = (
            'http://localhost:9000/quadratech/avatars/abc/def.jpg'
        )
        self._authenticate(self.teacher)

        file = _make_uploaded_image()
        response = self.client.post(
            '/api/auth/me/avatar/',
            {'file': file},
            format='multipart',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.teacher.refresh_from_db()
        self.assertEqual(
            self.teacher.profile_image_url,
            'http://localhost:9000/quadratech/avatars/abc/def.jpg',
        )

    @patch('apps.users.api.views.upload_avatar')
    def test_response_includes_user_data(self, mock_upload):
        mock_upload.return_value = 'http://localhost:9000/quadratech/avatars/abc.jpg'
        self._authenticate(self.teacher)

        file = _make_uploaded_image()
        response = self.client.post(
            '/api/auth/me/avatar/',
            {'file': file},
            format='multipart',
        )
        self.assertEqual(response.data['email'], self.teacher.email)
        self.assertEqual(response.data['id'], str(self.teacher.id))

    def test_upload_without_file_returns_400(self):
        self._authenticate(self.teacher)
        response = self.client.post('/api/auth/me/avatar/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch('apps.users.api.views.upload_avatar')
    def test_validation_error_returns_400(self, mock_upload):
        mock_upload.side_effect = AvatarValidationError('Formato inválido')
        self._authenticate(self.teacher)

        file = _make_uploaded_image()
        response = self.client.post(
            '/api/auth/me/avatar/',
            {'file': file},
            format='multipart',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Formato inválido', response.data['detail'])

    @patch('apps.users.api.views.upload_avatar')
    def test_unexpected_error_returns_500(self, mock_upload):
        mock_upload.side_effect = RuntimeError('MinIO down')
        self._authenticate(self.teacher)

        file = _make_uploaded_image()
        response = self.client.post(
            '/api/auth/me/avatar/',
            {'file': file},
            format='multipart',
        )
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)

    def test_unauthenticated_returns_401(self):
        file = _make_uploaded_image()
        response = self.client.post(
            '/api/auth/me/avatar/',
            {'file': file},
            format='multipart',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @patch('apps.users.api.views.delete_avatar_by_url')
    @patch('apps.users.api.views.upload_avatar')
    def test_deletes_previous_avatar(self, mock_upload, mock_delete):
        mock_upload.return_value = 'http://localhost:9000/quadratech/avatars/new.jpg'
        self.teacher.profile_image_url = (
            'http://localhost:9000/quadratech/avatars/old.jpg'
        )
        self.teacher.save()
        self._authenticate(self.teacher)

        file = _make_uploaded_image()
        response = self.client.post(
            '/api/auth/me/avatar/',
            {'file': file},
            format='multipart',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        mock_delete.assert_called_once_with(
            'http://localhost:9000/quadratech/avatars/old.jpg'
        )

    @patch('apps.users.api.views.delete_avatar_by_url')
    @patch('apps.users.api.views.upload_avatar')
    def test_does_not_delete_if_no_previous(self, mock_upload, mock_delete):
        mock_upload.return_value = 'http://localhost:9000/quadratech/avatars/new.jpg'
        # teacher.profile_image_url é None por padrão
        self._authenticate(self.teacher)

        file = _make_uploaded_image()
        self.client.post(
            '/api/auth/me/avatar/',
            {'file': file},
            format='multipart',
        )

        mock_delete.assert_not_called()

    @patch('apps.users.api.views.upload_avatar')
    def test_logs_activity_on_success(self, mock_upload):
        mock_upload.return_value = 'http://localhost:9000/quadratech/avatars/abc.jpg'
        self._authenticate(self.teacher)
        ActivityLog.objects.all().delete()

        file = _make_uploaded_image()
        self.client.post(
            '/api/auth/me/avatar/',
            {'file': file},
            format='multipart',
        )

        self.assertTrue(
            ActivityLog.objects.filter(
                user=self.teacher,
                action_type=ActivityLog.ActionChoices.UPDATE,
                entity_type=ActivityLog.EntityChoices.USER,
                entity_id=self.teacher.id,
            ).exists()
        )

    @patch('apps.users.api.views.upload_avatar')
    def test_does_not_log_on_failure(self, mock_upload):
        mock_upload.side_effect = AvatarValidationError('inválido')
        self._authenticate(self.teacher)
        ActivityLog.objects.all().delete()

        file = _make_uploaded_image()
        self.client.post(
            '/api/auth/me/avatar/',
            {'file': file},
            format='multipart',
        )

        self.assertFalse(
            ActivityLog.objects.filter(
                action_type=ActivityLog.ActionChoices.UPDATE,
                entity_type=ActivityLog.EntityChoices.USER,
            ).exists()
        )


class AvatarUploadIntegrationTests(AuthBaseTestCase):
    """
    Testes de integração: view + service juntos (só o boto3 é mockado).
    """

    @patch('apps.users.services.avatar._get_s3_client')
    def test_full_flow_with_real_processing(self, mock_get_client):
        mock_s3 = MagicMock()
        mock_get_client.return_value = mock_s3
        self._authenticate(self.teacher)

        file = _make_uploaded_image(1200, 800, 'JPEG')
        response = self.client.post(
            '/api/auth/me/avatar/',
            {'file': file},
            format='multipart',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.teacher.refresh_from_db()
        self.assertIsNotNone(self.teacher.profile_image_url)
        self.assertTrue(
            self.teacher.profile_image_url.startswith(
                'http://localhost:9000/quadratech/avatars/'
            )
        )
        self.assertEqual(mock_s3.put_object.call_count, 1)

    @patch('apps.users.services.avatar._get_s3_client')
    def test_invalid_format_rejected_end_to_end(self, mock_get_client):
        mock_s3 = MagicMock()
        mock_get_client.return_value = mock_s3
        self._authenticate(self.teacher)

        # GIF deve ser rejeitado
        buf = io.BytesIO()
        Image.new('RGB', (100, 100)).save(buf, format='GIF')
        file = SimpleUploadedFile(
            'test.gif', buf.getvalue(), content_type='image/gif',
        )

        response = self.client.post(
            '/api/auth/me/avatar/',
            {'file': file},
            format='multipart',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(mock_s3.put_object.call_count, 0)
