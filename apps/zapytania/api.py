"""POST /api/zapytania/ — przyjmuje zapytanie od chat_proxy (sudomie.pl), serwer–serwer.
Pusty ZAPYTANIA_TOKEN = endpointu nie ma (404) — flaga funkcji. Token w nagłówku Authorization: Bearer …"""
import hmac
import json

from django.conf import settings
from django.http import Http404, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .services import BledneZapytanie, przyjmij

MAX_BAJTOW = 20_000  # zapytanie z formularza to ~1 kB; większe = nie nasze


@csrf_exempt  # uwierzytelnienie tokenem, nie ciasteczkiem — CSRF nie dotyczy
@require_POST
def zapytania(request):
    token = settings.ZAPYTANIA_TOKEN
    if not token:
        raise Http404
    podany = request.headers.get('Authorization', '').removeprefix('Bearer ').strip()
    if not hmac.compare_digest(podany.encode(), token.encode()):
        return JsonResponse({'blad': 'zły token'}, status=401)
    if len(request.body) > MAX_BAJTOW:
        return JsonResponse({'blad': 'za duże'}, status=413)
    try:
        dane = json.loads(request.body)
        if not isinstance(dane, dict):
            raise ValueError
        z, nowe = przyjmij(dane)
    except (ValueError, json.JSONDecodeError) as e:
        return JsonResponse({'blad': getattr(e, 'bledy', 'niepoprawny JSON')}, status=400)
    return JsonResponse({'id': z.pk, 'nowe': nowe}, status=201 if nowe else 200)


__all__ = ['zapytania', 'BledneZapytanie']
