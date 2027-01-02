from datetime import time

from rest_framework import status

from apps.classes.tests.base import ClassesBaseTestCase


class ClassFilterTests(ClassesBaseTestCase):

    def setUp(self):
        super().setUp()
        self.c1 = self._class(
            acronym_and_year='FUT-2026',
            course_name='Futsal',
            shift=self.shift_morning,
            class_days=['MON', 'WED'],
            start_time=time(10, 0), end_time=time(11, 0),
        )
        self.c2 = self._class(
            acronym_and_year='VOL-2026',
            course_name='Vôlei',
            shift=self.shift_afternoon,
            class_days=['TUE', 'THU'],
            start_time=time(14, 0), end_time=time(15, 0),
        )
        self.c3 = self._class(
            acronym_and_year='BAS-2025',
            course_name='Basquete',
            shift=self.shift_evening,
            class_days=['FRI'],
            start_time=time(19, 0), end_time=time(20, 0),
        )

    def _list(self, **params):
        self._authenticate(self.admin)
        query = '&'.join(f'{k}={v}' for k, v in params.items())
        return self.client.get(f'/api/classes/?{query}' if query else '/api/classes/')

    def test_default_lists_all_active(self):
        response = self._list()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 3)

    def test_filter_by_course_name_icontains(self):
        response = self._list(course_name='fut')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['course_name'], 'Futsal')

    def test_filter_by_course_name_partial(self):
        response = self._list(course_name='a')
        # Futsal, Basquete
        self.assertEqual(response.data['count'], 2)

    def test_filter_by_shift_id(self):
        response = self._list(shift=str(self.shift_morning.id))
        self.assertEqual(response.data['count'], 1)

    def test_filter_by_shift_name(self):
        response = self._list(shift_name='AFTERNOON')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['course_name'], 'Vôlei')

    def test_filter_by_class_days_single(self):
        response = self._list(class_days='MON')
        self.assertEqual(response.data['count'], 1)

    def test_filter_by_class_days_overlap(self):
        """?class_days=MON,TUE → classes com MON OU TUE."""
        response = self._list(class_days='MON,TUE')
        self.assertEqual(response.data['count'], 2)

    def test_filter_by_class_days_nonexistent(self):
        response = self._list(class_days='SUN')
        self.assertEqual(response.data['count'], 0)

    def test_filter_by_year(self):
        response = self._list(year='2025')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['acronym_and_year'], 'BAS-2025')

    def test_filter_by_acronym(self):
        response = self._list(acronym='FUT')
        self.assertEqual(response.data['count'], 1)

    def test_combined_filters(self):
        response = self._list(course_name='Futsal', shift_name='MORNING')
        self.assertEqual(response.data['count'], 1)

    def test_combined_filters_no_match(self):
        response = self._list(course_name='Futsal', shift_name='AFTERNOON')
        self.assertEqual(response.data['count'], 0)

    def test_empty_result_when_filter_matches_nothing(self):
        response = self._list(course_name='Inexistente')
        self.assertEqual(response.data['count'], 0)
        self.assertEqual(response.data['results'], [])


class ClassIsActiveFilterTests(ClassesBaseTestCase):

    def setUp(self):
        super().setUp()
        self.active = self._class(acronym_and_year='A-2026')
        self.inactive = self._class(
            acronym_and_year='B-2026', is_active=False,
        )

    def test_default_hides_inactive(self):
        self._authenticate(self.admin)
        response = self.client.get('/api/classes/')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], str(self.active.id))

    def test_is_active_false_shows_only_inactive(self):
        self._authenticate(self.admin)
        response = self.client.get('/api/classes/?is_active=false')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], str(self.inactive.id))

    def test_is_active_all_shows_both(self):
        self._authenticate(self.admin)
        response = self.client.get('/api/classes/?is_active=all')
        self.assertEqual(response.data['count'], 2)

    def test_retrieve_returns_inactive(self):
        """Retrieve NÃO filtra por is_active — admin precisa acessar
        para reativar."""
        self._authenticate(self.admin)
        response = self.client.get(f'/api/classes/{self.inactive.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
