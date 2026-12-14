from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    """10 rows per page. Clients can ask for more with ?page_size= up to 50."""

    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50
