from rest_framework.pagination import PageNumberPagination


class StandardResultsSetPagination(PageNumberPagination):
    """
    Paginação padrão do QuadraTech.

    Configuração:
    - page_size: 20 itens por página (padrão)
    - page_size_query_param: ?page_size=N (permite ao cliente escolher,
      limitado por max_page_size)
    - max_page_size: 100 (limite máximo)
    - page_query_param: ?page=N (página solicitada)

    Resposta:
        {
            "count": 100,
            "next": "https://api/...?page=2",
            "previous": null,
            "results": [...]
        }

    Refs: RNF-PERF-01, RNF-PERF-02.
    """

    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100
    page_query_param = 'page'
