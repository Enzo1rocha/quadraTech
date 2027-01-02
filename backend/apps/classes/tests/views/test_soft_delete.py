from rest_framework import status

from apps.classes.models import Class, ClassShift
from apps.classes.tests.base import ClassesBaseTestCase


class ClassSoftDeleteTests(ClassesBaseTestCase):

    def setUp(self):
        super().setUp()
        self.c = self._class(acronym_and_year='FUT-2026')

    def test_admin_soft_deletes_class(self):
        self._authenticate(self.admin)
        response = self.client.delete(f'/api/classes/{self.c.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.c.refresh_from_db()
        self.assertFalse(self.c.is_active)
        # Não deletado fisicamente
        self.assertTrue(Class.objects.filter(id=self.c.id).exists())

    def test_director_can_soft_delete(self):
        self._authenticate(self.director)
        response = self.client.delete(f'/api/classes/{self.c.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_teacher_cannot_delete(self):
        self._authenticate(self.teacher)
        response = self.client.delete(f'/api/classes/{self.c.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.c.refresh_from_db()
        self.assertTrue(self.c.is_active)

    def test_support_cannot_delete(self):
        self._authenticate(self.support)
        response = self.client.delete(f'/api/classes/{self.c.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_deleted_class_hidden_from_list(self):
        self._authenticate(self.admin)
        self.client.delete(f'/api/classes/{self.c.id}/')
        response = self.client.get('/api/classes/')
        self.assertEqual(response.data['count'], 0)

    def test_deleted_class_visible_with_is_active_false(self):
        self._authenticate(self.admin)
        self.client.delete(f'/api/classes/{self.c.id}/')
        response = self.client.get('/api/classes/?is_active=false')
        self.assertEqual(response.data['count'], 1)

    def test_reactivate_via_patch(self):
        self.c.is_active = False
        self.c.save()
        self._authenticate(self.admin)
        response = self.client.patch(
            f'/api/classes/{self.c.id}/', {'is_active': True},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.c.refresh_from_db()
        self.assertTrue(self.c.is_active)


class ShiftHardDeleteTests(ClassesBaseTestCase):
    """ClassShift é hard delete (protegido por PROTECT)."""

    def test_shift_unused_can_be_deleted(self):
        unused = self.shift_integral  # ninguém usa
        self._authenticate(self.admin)
        response = self.client.delete(f'/api/class-shifts/{unused.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_shift_in_use_cannot_be_deleted(self):
        """Não permite excluir turno vinculado a uma turma."""
        self._class(shift=self.shift_morning)
        self._authenticate(self.admin)

        response = self.client.delete(
            f'/api/class-shifts/{self.shift_morning.id}/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertTrue(
            ClassShift.objects.filter(
                id=self.shift_morning.id
            ).exists()
        )
