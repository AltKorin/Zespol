"""Portal organizatora — cienka warstwa nad services.py. Osoba z sesji widzi tylko swojego organizatora (cudze = 404)."""
import uuid
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from inertia import render

from apps.comms.models import Message, MessageAudience
from apps.organizers.models import OsobaOrganizatora
from apps.panel.formularze import dane as _dane
from apps.zapytania.models import StatusZapytania, Zapytanie
from apps.zapytania.services import BledneZapytanie, przyjmij
from config.branza import biezaca

from . import services as s


def dane(request):
    """Śmieci w treści (zły JSON, lista zamiast obiektu) = puste dane, nie 500."""
    try:
        d = _dane(request)
    except ValueError:
        return {}
    return d if hasattr(d, 'get') else {}


def _wlaczony(widok):
    @wraps(widok)
    def w(request, *a, **kw):
        if not settings.PORTAL_ORGANIZATORA:
            raise Http404
        return widok(request, *a, **kw)
    return w


def portal_required(widok):
    @wraps(widok)
    @_wlaczony
    def w(request, *a, **kw):
        request.osoba = s.osoba_z_sesji(request)
        if not request.osoba:
            s.wyloguj(request)
            return redirect('portal:logowanie')
        return widok(request, *a, **kw)
    return w


def _post(request):
    if request.method != 'POST':
        raise Http404


def _naglowek(osoba):
    return {'obiekt': osoba.organizer.name, 'kto': osoba.imie}


# ── Logowanie ───────────────────────────────────────────────────────────────────────────────────────────

@_wlaczony
def logowanie(request):
    if s.osoba_z_sesji(request):
        return redirect('portal:sezon')
    wyslano = False
    if request.method == 'POST':
        d = dane(request)
        email = str(d.get('email') or '').strip()[:254]
        if not d.get('strona') and email:  # „strona” = pole-pułapka dla botów, człowiek go nie widzi
            for osoba in OsobaOrganizatora.objects.select_related('organizer').filter(email__iexact=email):
                s.wyslij_link(request, osoba)
        wyslano = True  # zawsze ta sama odpowiedź: nie zdradzamy, czy adres jest na liście
    return render(request, 'PortalLogowanie', {'wyslano': wyslano, 'demo': settings.DEMO})


@_wlaczony
def wejdz(request, token):
    osoba = s.odczytaj_link(token)
    if request.method == 'POST' and osoba:
        s.zaloguj(request, osoba)
        return redirect('portal:sezon')
    return render(request, 'PortalWejdz', {'osoba': _naglowek(osoba) if osoba else None, 'token': token})


@_wlaczony
def wyloguj(request):
    _post(request)
    s.wyloguj(request)
    return redirect('portal:logowanie')


# ── Sezon, wydarzenie, wiadomości ───────────────────────────────────────────────────────────────────────

@portal_required
def sezon(request):
    teraz = timezone.now()
    qs = s.wydarzenia_osoby(request.osoba)
    zapytania = Zapytanie.objects.filter(organizator_id=request.osoba.organizer_id,
                                         status__in=[StatusZapytania.NOWE, StatusZapytania.W_TOKU]).order_by('-utworzono')
    return render(request, 'PortalSezon', {
        **_naglowek(request.osoba),
        'nadchodzace': [s.wydarzenie_dla_hotelu(e) for e in qs.filter(end__gte=teraz).order_by('start')[:100]],
        'minione': [s.wydarzenie_dla_hotelu(e) for e in qs.filter(end__lt=teraz).order_by('-start')[:30]],
        'zapytania': [{'id': z.pk, 'termin': z.termin.isoformat() if z.termin else None, 'atrakcje': z.atrakcje,
                       'kiedy': timezone.localtime(z.utworzono).isoformat(), 'status': z.get_status_display()}
                      for z in zapytania[:20]],
    })


@portal_required
def wydarzenie(request, pk):
    e = get_object_or_404(s.wydarzenia_osoby(request.osoba).select_related('organizer'), pk=pk)
    if request.method == 'POST':
        tresc = str(dane(request).get('tresc') or '').strip()[:2000]
        if tresc:
            m = Message.objects.create(event=e, portal_author=request.osoba, body=tresc, audience=MessageAudience.ALL)
            s.powiadom_koordynatora(request, m)
            messages.success(request, 'Wysłano — koordynator zobaczy wiadomość przy wydarzeniu.')
        return redirect('portal:wydarzenie', pk=pk)
    return render(request, 'PortalWydarzenie', {
        **_naglowek(request.osoba), 'w': {**s.wydarzenie_dla_hotelu(e), 'uwagi': e.organizer_note},
        'wiadomosci': [{'id': m.pk, 'kto': m.kto, 'my': m.portal_author_id is not None,
                        'tresc': m.body, 'kiedy': m.created_at.isoformat()}
                       for m in e.messages.filter(audience=MessageAudience.ALL).select_related('author', 'portal_author')],
    })


# ── Zamów termin ────────────────────────────────────────────────────────────────────────────────────────

@portal_required
def zamow(request):
    o = request.osoba
    rodzaje = [r['nazwa'] for r in biezaca()['rodzaje']]
    bledy, wartosci = {}, {}
    if request.method == 'POST':
        d = dane(request)
        wartosci = {k: d.get(k) for k in ('termin', 'uczestnicy', 'atrakcje', 'wiadomosc', 'klucz')}
        atrakcje = [a for a in (d.get('atrakcje') or []) if a in rodzaje] if isinstance(d.get('atrakcje'), list) else []
        if not d.get('termin'):
            bledy = {'termin': ['Podaj termin.']}
        else:
            try:
                z, _ = przyjmij({
                    'klucz': str(d.get('klucz') or uuid.uuid4().hex)[:80], 'zrodlo': 'portal', 'imie': o.imie,
                    'email': o.email, 'obiekt': o.organizer.name, 'miejscowosc': o.organizer.city,
                    'telefon': o.organizer.phone, 'termin': d.get('termin'), 'uczestnicy': d.get('uczestnicy') or None,
                    'atrakcje': atrakcje, 'wiadomosc': str(d.get('wiadomosc') or '')[:4000],
                })
                if not z.organizator_id:
                    Zapytanie.objects.filter(pk=z.pk).update(organizator=o.organizer)
                messages.success(request, 'Dziękujemy — koordynator odezwie się z potwierdzeniem terminu.')
                return redirect('portal:sezon')
            except BledneZapytanie as e:
                bledy = e.bledy
    return render(request, 'PortalZamow', {**_naglowek(o), 'rodzaje': rodzaje, 'bledy': bledy, 'wartosci': wartosci,
                                           'uczestnicy': biezaca()['uczestnicy'], 'klucz': uuid.uuid4().hex,
                                           'dzis': timezone.localdate().isoformat()})
