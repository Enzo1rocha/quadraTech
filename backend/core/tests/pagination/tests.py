from django.test import TestCase
from rest_framework.request import Request
from rest_framework.settings import api_settings
from rest_framework.test import APIRequestFactory

from core.pagination import StandardResultsSetPagination


class StandardResultsSetPaginationTests(TestCase):
    """Testes para a paginação padrão do QuadraTech. Ref: RNF-PERF-01."""

    def setUp(self):
        self.factory = APIRequestFactory()
        self.paginator = StandardResultsSetPagination()

    def _make_request(self, path='/', params=None):
        return Request(self.factory.get(path, params or {}))

    # ------------------------------------------------------------------
    # Configuração da classe
    # ------------------------------------------------------------------

    def test_class_defaults(self):
        """Atributos da classe seguem o SRS."""
        self.assertEqual(self.paginator.page_size, 20)
        self.assertEqual(self.paginator.page_size_query_param, 'page_size')
        self.assertEqual(self.paginator.max_page_size, 100)
        self.assertEqual(self.paginator.page_query_param, 'page')

    def test_settings_uses_custom_pagination_class(self):
        """DEFAULT_PAGINATION_CLASS aponta para a classe customizada."""
        self.assertEqual(
            api_settings.DEFAULT_PAGINATION_CLASS,
            StandardResultsSetPagination,
        )

    # ------------------------------------------------------------------
    # Comportamento de paginação
    # ------------------------------------------------------------------

    def test_default_page_returns_20_items(self):
        """Sem parâmetro, retorna 20 itens (page_size)."""
        items = list(range(50))
        request = self._make_request()
        self.paginator.paginate_queryset(items, request)
        self.assertEqual(len(self.paginator.page), 20)

    def test_page_param_selects_page(self):
        """?page=2 retorna a segunda página."""
        items = list(range(50))
        request = self._make_request(params={'page': '2'})
        self.paginator.paginate_queryset(items, request)
        self.assertEqual(self.paginator.page.number, 2)
        self.assertEqual(self.paginator.page[0], 20)

    def test_page_size_query_param_overrides_default(self):
        """?page_size=10 sobrescreve o padrão."""
        items = list(range(50))
        request = self._make_request(params={'page_size': '10'})
        self.paginator.paginate_queryset(items, request)
        self.assertEqual(len(self.paginator.page), 10)

    def test_max_page_size_caps_request(self):
        """?page_size=500 é limitado a 100 (max_page_size)."""
        items = list(range(150))
        request = self._make_request(params={'page_size': '500'})
        self.paginator.paginate_queryset(items, request)
        self.assertEqual(len(self.paginator.page), 100)

    # ------------------------------------------------------------------
    # Fallbacks e casos de borda
    # ------------------------------------------------------------------

    def test_invalid_page_size_falls_back_to_default(self):
        """?page_size=abc cai no padrão (20)."""
        items = list(range(50))
        request = self._make_request(params={'page_size': 'abc'})
        self.paginator.paginate_queryset(items, request)
        self.assertEqual(len(self.paginator.page), 20)

    def test_negative_page_size_falls_back_to_default(self):
        """?page_size=-5 cai no padrão (20)."""
        items = list(range(50))
        request = self._make_request(params={'page_size': '-5'})
        self.paginator.paginate_queryset(items, request)
        self.assertEqual(len(self.paginator.page), 20)

    def test_empty_list(self):
        """Lista vazia retorna count=0."""
        request = self._make_request()
        page = self.paginator.paginate_queryset([], request)
        response = self.paginator.get_paginated_response(page)
        self.assertEqual(response.data['count'], 0)
        self.assertEqual(response.data['results'], [])

    # ------------------------------------------------------------------
    # Formato da resposta
    # ------------------------------------------------------------------

    def test_response_shape(self):
        """Resposta tem count, next, previous, results."""
        items = list(range(50))
        request = self._make_request()
        page = self.paginator.paginate_queryset(items, request)
        response = self.paginator.get_paginated_response(page)

        self.assertIn('count', response.data)
        self.assertIn('next', response.data)
        self.assertIn('previous', response.data)
        self.assertIn('results', response.data)

        self.assertEqual(response.data['count'], 50)
        self.assertEqual(len(response.data['results']), 20)
        self.assertIsNotNone(response.data['next'])
        self.assertIsNone(response.data['previous'])
