"""Zmienne dostępne w każdym szablonie."""

from django.conf import settings


def demo_mode(request):
    # Pasek „wersja demonstracyjna" + <meta name="robots" content="noindex">
    # w base.html — patrz DEMO w settings.py o tym, czemu robots.txt nie wystarczy.
    return {'DEMO': settings.DEMO, 'brand': settings.BRAND}
