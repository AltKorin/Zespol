from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login
from django.http import Http404
from django.shortcuts import redirect
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from inertia import render

from apps.panel.formularze import dane


def _dalej(request):
    url = request.GET.get('next') or '/'
    return url if url_has_allowed_host_and_scheme(url, {request.get_host()}, require_https=request.is_secure()) else '/'


def logowanie(request):
    """Logowanie loginem i hasłem (LoginEvent zapisują sygnały w signals.py, także nieudane próby)."""
    if request.user.is_authenticated:
        return redirect(_dalej(request))
    blad = ''
    if request.method == 'POST':
        d = dane(request)
        user = authenticate(request, username=(d.get('login') or '').strip(), password=d.get('haslo') or '')
        if user:
            login(request, user)
            return redirect(_dalej(request))
        blad = 'Zły login albo hasło.'
    return render(request, 'Logowanie', {'blad': blad, 'sso': {'nazwa': settings.OIDC_NAZWA} if settings.OIDC_ISSUER else None,
                                         'demo_konta': [k for k in DEMO_KONTA if k != 'hotel' or settings.PORTAL_ORGANIZATORA] if settings.DEMO else []})


# Instalacja demo: wejście jednym kliknięciem jako przykładowa osoba (konta z seed_demo). Poza DEMO=True — 404.
DEMO_KONTA = {'koordynator': 'koordynator', 'animator': 'animator1', 'hotel': None}  # hotel = osoba z portalu klienta


def demo_wejdz(request, kto):
    if not settings.DEMO or request.method != 'POST' or kto not in DEMO_KONTA:
        raise Http404
    if kto == 'hotel':
        return _demo_hotel(request)
    user = get_user_model().objects.filter(username=DEMO_KONTA[kto], is_active=True).first()
    if not user:
        raise Http404
    login(request, user, backend='django.contrib.auth.backends.ModelBackend')
    return redirect('/moje/' if kto == 'animator' else '/')


def _demo_hotel(request):
    """Recepcja hotelu z największą liczbą nadchodzących wydarzeń — portal klienta w demie."""
    from django.db.models import Count, Q

    from apps.organizers.models import OsobaOrganizatora
    from apps.portal import services as portal
    if not settings.PORTAL_ORGANIZATORA:
        raise Http404
    osoba = OsobaOrganizatora.objects.filter(funkcja='recepcja').annotate(
        n=Count('organizer__events', filter=Q(organizer__events__start__gte=timezone.now()))).order_by('-n').first()
    if not osoba:
        raise Http404
    portal.zaloguj(request, osoba)
    return redirect('portal:sezon')

