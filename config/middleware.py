from django.conf import settings
from django.contrib import messages
from django.middleware.csrf import get_token
from inertia import share

from config.branza import biezaca


def _nowe_zapytania(user):
    if not user.is_authenticated or user.role not in ('owner', 'coordinator'):
        return 0
    from apps.zapytania.models import StatusZapytania, Zapytanie
    return Zapytanie.objects.filter(status=StatusZapytania.NOWE).count()


class WspolneDaneMiddleware:
    """Dane dostępne na każdej stronie React: nazwa, użytkownik, komunikaty, tryb demo."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        get_token(request)  # ustawia ciasteczko XSRF-TOKEN, z którego axios (Inertia) bierze token
        user = request.user
        share(
            request,
            marka=settings.BRAND,
            branza=lambda: {k: biezaca()[k] for k in ('wykonawca', 'zlecenie', 'uczestnicy', 'rodzaje')},
            demo=settings.DEMO,
            uzytkownik=lambda: ({'nazwa': user.get_full_name() or user.username, 'rola': user.role}
                                if user.is_authenticated else None),
            nowe_zapytania=lambda: _nowe_zapytania(user),
            komunikaty=lambda: [{'tekst': str(m), 'poziom': m.level_tag} for m in messages.get_messages(request)],
        )
        return self.get_response(request)
