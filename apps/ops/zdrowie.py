from django.db import connection
from django.http import HttpResponse


def zdrowie(request):
    """Healthcheck Dockera: aplikacja odpowiada i baza jest osiągalna."""
    with connection.cursor() as c:
        c.execute('SELECT 1')
    return HttpResponse('ok', content_type='text/plain')
