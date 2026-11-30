"""Portal organizatora: logowanie linkiem z maila, widok sezonu dla hotelu, powiadomienia.

Prawa (apps/portal/test_portal_laws.py):
- odczytaj_link(utworz_link(o)) == o dla istniejącej osoby z niezmienionym kluczem.
- zmieniony token, zmieniony klucz osoby, usunięta osoba albo przeterminowany link → None, nigdy wyjątek.
- osoba z sesji zawsze należy do jednego organizatora; wydarzenia_osoby() nie zwraca cudzych wydarzeń.
- wyslij_link() wysyła najwyżej jeden mail na PORTAL_LINK_ODSTEP_MIN minut na osobę.
"""
from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.core.mail import EmailMessage
from django.urls import reverse
from django.utils import timezone

from apps.events.models import Event, EventStatus
from apps.organizers.models import OsobaOrganizatora
from config.branza import biezaca

SOL = 'portal-organizatora-link'
KLUCZ_SESJI = 'portal'

# Status dla hotelu: bez kuchni agencji („nieobsadzone”, „zaproponowane” to dla hotelu „w przygotowaniu”).
STATUS_HOTELU = {
    EventStatus.DRAFT: ('W przygotowaniu', 'uwaga'), EventStatus.UNSTAFFED: ('W przygotowaniu', 'uwaga'),
    EventStatus.PROPOSED: ('W przygotowaniu', 'uwaga'), EventStatus.CONFIRMED: ('Potwierdzone', 'ok'),
    EventStatus.IN_PROGRESS: ('Trwa', 'ok'), EventStatus.DONE: ('Odbyło się', 'szary'),
    EventStatus.SETTLED: ('Odbyło się', 'szary'), EventStatus.CANCELLED: ('Odwołane', 'szary'),
}


# ── Link i sesja ────────────────────────────────────────────────────────────────────────────────────────

def utworz_link(osoba):
    return signing.dumps({'o': osoba.pk, 'k': osoba.klucz}, salt=SOL)


def odczytaj_link(token):
    """Osoba z tokenu albo None (zły, cudzy, przeterminowany token; osoba usunięta albo z nowym kluczem)."""
    try:
        d = signing.loads(token, salt=SOL, max_age=timedelta(days=settings.PORTAL_LINK_DNI))
        return OsobaOrganizatora.objects.select_related('organizer').get(pk=d['o'], klucz=d['k'])
    except (signing.BadSignature, OsobaOrganizatora.DoesNotExist, KeyError, TypeError, ValueError):
        return None


def zaloguj(request, osoba):
    request.session.cycle_key()  # bez przejęcia sesji sprzed logowania
    request.session[KLUCZ_SESJI] = {'o': osoba.pk, 'k': osoba.klucz}
    request.session.set_expiry(timedelta(days=settings.PORTAL_SESJA_DNI))
    OsobaOrganizatora.objects.filter(pk=osoba.pk).update(ostatnio=timezone.now())


def osoba_z_sesji(request):
    d = request.session.get(KLUCZ_SESJI)
    if not isinstance(d, dict):
        return None
    try:
        return OsobaOrganizatora.objects.select_related('organizer').get(pk=d.get('o'), klucz=d.get('k'))
    except (OsobaOrganizatora.DoesNotExist, ValueError, TypeError):
        return None


def wyloguj(request):
    request.session.pop(KLUCZ_SESJI, None)


# ── Maile ───────────────────────────────────────────────────────────────────────────────────────────────

def _mail(temat, tresc, do):
    EmailMessage(subject=temat, body=tresc, to=do,
                 reply_to=[settings.KONTAKT_EMAIL] if settings.KONTAKT_EMAIL else None).send()


def _tresc_linku(osoba, url, logowanie):
    """(temat, treść): kto jeszcze nie był w portalu, dostaje zaproszenie; kto był — zwykły link do logowania."""
    o, dni, marka = osoba.organizer, settings.PORTAL_LINK_DNI, settings.BRAND
    if osoba.ostatnio is None:
        return (f'Zaproszenie do portalu {marka} dla {o}',
                f'Dzień dobry,\n\nzapraszamy do naszego portalu dla hoteli i ośrodków — dostęp dla: {o}. W jednym miejscu:\n\n'
                f'- zamówicie termin animacji dla dzieci i rodzin,\n'
                f'- zobaczycie, które terminy są potwierdzone i ilu {biezaca()["wykonawca"]["dopelniacz_mn"]} przyjedzie,\n'
                f'- napiszecie do koordynatora przy konkretnym wydarzeniu.\n\n'
                f'Bez hasła i bez zakładania konta — wystarczy kliknąć:\n\n{url}\n\n'
                f'Link działa {dni} dni. Później wystarczy wpisać ten adres e-mail na stronie {logowanie}\n\n'
                f'Do zobaczenia,\n{marka}')
    return (f'{marka}: link do portalu — {o}',
            f'Dzień dobry,\n\noto nowy link do portalu {o} (wydarzenia, status, wiadomości od koordynatora):\n\n{url}\n\n'
            f'Link działa {dni} dni.\n\n{marka}')


def wyslij_link(request, osoba, teraz=None):
    """Mail z linkiem do portalu. Zwraca False (bez maila), gdy poprzedni wyszedł mniej niż PORTAL_LINK_ODSTEP_MIN temu."""
    teraz = teraz or timezone.now()
    if osoba.link_wyslany and teraz - osoba.link_wyslany < timedelta(minutes=settings.PORTAL_LINK_ODSTEP_MIN):
        return False
    url = request.build_absolute_uri(reverse('portal:wejdz', args=[utworz_link(osoba)]))
    temat, tresc = _tresc_linku(osoba, url, request.build_absolute_uri(reverse('portal:logowanie')))
    _mail(temat, tresc, [osoba.email])
    OsobaOrganizatora.objects.filter(pk=osoba.pk).update(link_wyslany=teraz)
    osoba.link_wyslany = teraz
    return True


def powiadom_hotel(request, wiadomosc):
    """Nowa wiadomość „widzi też organizator” → mail do osób klienta, które chcą powiadomień."""
    e = wiadomosc.event
    do = list(e.organizer.osoby.filter(powiadomienia=True).values_list('email', flat=True))
    if not do or not settings.PORTAL_ORGANIZATORA:
        return 0
    url = request.build_absolute_uri(reverse('portal:wydarzenie', args=[e.pk]))
    _mail(f'{settings.BRAND}: wiadomość — {e.title}',
          f'Nowa wiadomość od koordynatora w sprawie: {e.title} '
          f'({timezone.localtime(e.start):%d.%m.%Y, %H:%M}).\n\n{wiadomosc.body}\n\nOdpowiedź i szczegóły: {url}\n\n'
          f'{settings.BRAND}', do)
    return len(do)


def powiadom_koordynatora(request, wiadomosc):
    """Odpowiedź hotelu z portalu → mail na KONTAKT_EMAIL (wiadomość i tak jest na karcie wydarzenia)."""
    if not settings.KONTAKT_EMAIL:
        return False
    e = wiadomosc.event
    url = request.build_absolute_uri(f'/wydarzenia/{e.pk}/')
    _mail(f'{e.organizer}: wiadomość — {e.title}', f'{wiadomosc.kto} napisał(a) w portalu:\n\n{wiadomosc.body}\n\n{url}',
          [settings.KONTAKT_EMAIL])
    return True


# ── Co widzi hotel ──────────────────────────────────────────────────────────────────────────────────────

def wydarzenia_osoby(osoba):
    return Event.objects.filter(organizer_id=osoba.organizer_id).prefetch_related('assignments')


def _ilu(n):
    w = biezaca()['wykonawca']
    if n == 1:
        return f'1 {w["jeden"]}'
    return f'{n} {w["wielu"] if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else w["dopelniacz_mn"]}'


def wydarzenie_dla_hotelu(e):
    nazwa, ton = STATUS_HOTELU.get(e.status, ('W przygotowaniu', 'uwaga'))
    if e.status == EventStatus.CONFIRMED and e.staffed_count:
        nazwa = f'Potwierdzone · przyjedzie {_ilu(e.staffed_count)}'
    return {'id': e.pk, 'tytul': e.title, 'rodzaj': e.kind_label, 'start': timezone.localtime(e.start).isoformat(),
            'koniec': timezone.localtime(e.end).isoformat(), 'miejsce': ', '.join(x for x in (e.venue_name, e.address, e.city) if x),
            'uczestnicy': e.kids_count, 'status': nazwa, 'ton': ton}
