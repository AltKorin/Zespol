from django.conf import settings
from django.contrib import messages
from django.middleware.csrf import get_token
from inertia import share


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
            demo=settings.DEMO,
            uzytkownik=lambda: ({'nazwa': user.get_full_name() or user.username, 'rola': user.role}
                                if user.is_authenticated else None),
            komunikaty=lambda: [{'tekst': str(m), 'poziom': m.level_tag} for m in messages.get_messages(request)],
        )
        return self.get_response(request)
