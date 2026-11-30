"""Ekrany koordynatora w React (Inertia). Cienka warstwa: logika siedzi w serwisach apps/*/services.py,
reguły usuwania w usuwanie.py, opis pól formularzy w formularze.py."""
import calendar
from datetime import date, datetime, timedelta

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Case, Count, IntegerField, Max, Q, When
from django.http import Http404, HttpResponseNotAllowed, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from inertia import render

from apps.accounts.models import Role, User
from apps.billing import services as billing_services
from apps.billing.models import Invoice, InvoiceStatus, Payout, PayoutStatus
from apps.comms.models import ActivityLog, Message, MessageAudience
from apps.events import services as event_services
from apps.events.forms import EventForm
from apps.events.models import Assignment, AssignmentStatus, Equipment, EquipmentBooking, Event, EventStatus
from apps.ops import queries
from apps.ops.decorators import staff_required
from apps.organizers.models import Organizer, OrganizerStatus, OsobaOrganizatora
from apps.portal import services as portal
from apps.teams.models import Skill, Team
from apps.zapytania.models import Zapytanie
from apps.zapytania.services import ZapytanieRecznieForm
from config.branza import biezaca

from . import usuwanie
from .formularze import dane, pola
from .forms import EquipmentForm, FakturaForm, OrganizerForm, OsobaForm, OsobaKlientaForm, SkillForm, TeamForm, WyplataForm

TON = {  # status wydarzenia → kolor etykiety w React
    EventStatus.DRAFT: 'szary', EventStatus.UNSTAFFED: 'alarm', EventStatus.PROPOSED: 'uwaga',
    EventStatus.CONFIRMED: 'ok', EventStatus.IN_PROGRESS: 'ok', EventStatus.DONE: 'info',
    EventStatus.SETTLED: 'szary', EventStatus.CANCELLED: 'szary',
}


def _post_only(request):
    if request.method != 'POST':
        raise Http404


def _wroc(request, d, domyslny):
    """Powrót po akcji tylko na adres w naszym serwisie (bez otwartego przekierowania)."""
    url = d.get('wroc') or ''
    return url if url_has_allowed_host_and_scheme(url, {request.get_host()}, require_https=request.is_secure()) else domyslny


def _zl(kwota):
    return float(kwota or 0)


def wydarzenie_wiersz(e):
    return {
        'id': e.pk, 'tytul': e.title, 'rodzaj': e.kind_label, 'miasto': e.city,
        'start': timezone.localtime(e.start).isoformat(), 'koniec': timezone.localtime(e.end).isoformat(),
        'status': e.status, 'status_nazwa': e.get_status_display(), 'ton': 'alarm' if e.is_unstaffed else TON[e.status],
        'bez_obsady': e.is_unstaffed, 'organizator': str(e.organizer),
        'obsada': [{'nazwa': str(a.team or a.animator), 'kolor': a.team.color if a.team else None}
                   for a in e.assignments.all() if a.status not in ('cancelled', 'declined', 'expired')],
        'obsadzone': e.staffed_count, 'wymagane': e.required_animators,
    }


# ── Rzeczy z listą + dodaj / zmień / usuń (pages/Lista.tsx + pages/Formularz.tsx) ────────────────────────

def _odmiana(n, jeden, kilka, wiele):
    return usuwanie._l(n, jeden, kilka, wiele)


KOLEJNOSC_STATUSU = Case(*(When(status=s, then=i) for i, s in enumerate(
    [OrganizerStatus.KEY, OrganizerStatus.ACTIVE, OrganizerStatus.NEW, OrganizerStatus.DORMANT])), output_field=IntegerField())


def _w_portalu(o):
    if not o.osob:
        return '—'
    if not o.ostatnio:  # krótko: kolumna w tabeli nie może się łamać na pięć linii
        return usuwanie._l(o.osob, 'zaproszona', 'zaproszone', 'zaproszonych')
    return f'{o.osob} · ostatnio {timezone.localtime(o.ostatnio):%d.%m}'


def _organizatorzy(q):
    """Wykaz klientów: najpierw kluczowi i aktywni (współpraca), uśpieni na końcu; kto z obiektu jest w portalu."""
    qs = Organizer.objects.annotate(n=Count('events', distinct=True), osob=Count('osoby', distinct=True),
                                    ostatnio=Max('osoby__ostatnio'), kolejnosc=KOLEJNOSC_STATUSU).order_by('kolejnosc', 'name')
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(city__icontains=q) | Q(contact_person__icontains=q))
    portal_on = settings.PORTAL_ORGANIZATORA
    return ['Nazwa', 'Typ', 'Współpraca', 'Kontakt', 'Miasto', 'Wydarzeń'] + (['W portalu'] if portal_on else []), [
        (o, [o.name, o.get_type_display(), o.get_status_display(), ' · '.join(x for x in (o.contact_person, o.phone) if x) or '—',
             o.city or '—', str(o.n)] + ([_w_portalu(o)] if portal_on else []), o.status == OrganizerStatus.DORMANT) for o in qs]


def _kontakty(q):
    qs = OsobaOrganizatora.objects.select_related('organizer')
    if q:
        qs = qs.filter(Q(imie__icontains=q) | Q(email__icontains=q) | Q(organizer__name__icontains=q))
    return ['Osoba', 'Klient', 'Funkcja', 'E-mail', 'Powiadomienia', 'Ostatnio w portalu'], [
        (o, [o.imie, o.organizer.name, o.funkcja or '—', o.email, 'tak' if o.powiadomienia else 'nie',
             f'{timezone.localtime(o.ostatnio):%d.%m.%Y %H:%M}' if o.ostatnio else 'jeszcze nie'], False) for o in qs]


def _po_dodaniu_kontaktu(request, osoba):
    portal.wyslij_link(request, osoba)
    return f'Dodano: {osoba}. Wysłaliśmy zaproszenie do portalu na {osoba.email}.'


def _zespoly(q):
    dzis, od = timezone.localdate(), timezone.now() - timedelta(days=30)
    qs = Team.objects.select_related('lead').prefetch_related('memberships').order_by('-is_active', 'name')
    if q:
        qs = qs.filter(name__icontains=q)
    wiersze = []
    for t in qs:
        potw = t.confirmation_rate(od)
        wiersze.append((t, [{'tekst': t.name, 'kolor': t.color}, str(t.lead or '—'), str(t.members.count()),
                            t.base_city or '—', f'{round(t.utilization(dzis) * 100)}%',
                            f'{potw}%' if potw is not None else '—'], not t.is_active))
    return ['Zespół', 'Lider', 'Osób', 'Miasto', 'Obłożenie dziś', 'Potwierdzenia (30 dni)'], wiersze


def _osoby(q):
    qs = User.objects.filter(is_superuser=False, role__in=[Role.ANIMATOR, Role.COORDINATOR, Role.OWNER]).select_related('animator').prefetch_related(
        'memberships__team', 'animator__skills').order_by('-is_active', 'display_name', 'last_name')
    if q:
        qs = qs.filter(Q(display_name__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q)
                       | Q(username__icontains=q))
    wiersze = []
    for u in qs:
        p = getattr(u, 'animator', None)
        zespoly = ', '.join(m.team.name for m in u.memberships.all() if not m.left_at) or '—'
        wiersze.append((u, [str(u), u.get_role_display(), u.username, u.phone or '—', zespoly,
                            ', '.join(s.name for s in p.skills.all()) if p else '—',
                            f'{p.default_fee:.0f} zł' if p and p.default_fee else '—'], not u.is_active))
    return ['Imię i nazwisko', 'Rola', 'Login', 'Telefon', 'Zespoły', 'Umiejętności', 'Stawka'], wiersze


def _umiejetnosci(q):
    qs = Skill.objects.annotate(o=Count('animators', distinct=True), z=Count('teams', distinct=True))
    if q:
        qs = qs.filter(name__icontains=q)
    return ['Umiejętność', 'Osób', 'Zespołów'], [(s, [s.name, str(s.o), str(s.z)], False) for s in qs]


def _sprzet(q):
    qs = Equipment.objects.annotate(r=Count('bookings'))
    if q:
        qs = qs.filter(name__icontains=q)
    return ['Sprzęt', 'Ilość', 'Rezerwacji'], [(x, [x.name, str(x.total_qty), str(x.r)], False) for x in qs]


def _rzeczy():
    b = biezaca()
    w = b['wykonawca']
    return {
        'organizatorzy': dict(model=Organizer, form=OrganizerForm, lista=_organizatorzy, tytul='Organizatorzy',
                              jeden='organizatora', opis='Klienci: hotele, firmy, szkoły, osoby prywatne. '
                              'Na górze kluczowi i aktywni — firmy, z którymi współpracujecie (status zmienisz w „Zmień”).',
                              akcje=lambda o: [{'etykieta': 'Zaproś', 'url': f'/kontakty/nowy/?organizator={o.pk}',
                                                'get': True}] if settings.PORTAL_ORGANIZATORA else [],
                              linki=[{'href': '/kontakty/', 'etykieta': 'Osoby klientów z dostępem do portalu →'}]
                              if settings.PORTAL_ORGANIZATORA else []),
        'kontakty': dict(model=OsobaOrganizatora, form=OsobaKlientaForm, lista=_kontakty, tytul='Osoby klientów',
                         jeden='osobę', po_dodaniu=_po_dodaniu_kontaktu, flaga='PORTAL_ORGANIZATORA',
                         z_adresu={'organizator': 'organizer'},
                         akcje=lambda o: [{'etykieta': 'Wyślij zaproszenie' if o.ostatnio is None else 'Wyślij link',
                                           'url': f'/kontakty/{o.pk}/link/'}],
                         opis='Recepcja, kierownik, eventy po stronie hotelu: widzą swoje wydarzenia w portalu (link mailem, '
                              'bez hasła). Usunięcie osoby od razu odcina jej dostęp.',
                         linki=[{'href': '/organizatorzy/', 'etykieta': '← Organizatorzy'}]),
        'zespoly': dict(model=Team, form=TeamForm, lista=_zespoly, tytul='Zespoły', jeden='zespół',
                        opis=f'Zespoły {w["dopelniacz_mn"]}, także firmy partnerskie.'),
        'osoby': dict(model=User, form=OsobaForm, lista=_osoby, tytul=w['wielu'].capitalize(), jeden=w['dopelniacz'],
                      opis=f'Konta {w["dopelniacz_mn"]} (telefon) i koordynatorów (panel): stawki, umiejętności, zespoły.',
                      queryset=User.objects.filter(is_superuser=False)),
        'umiejetnosci': dict(model=Skill, form=SkillForm, lista=_umiejetnosci, tytul='Umiejętności',
                             jeden='umiejętność', opis='Do dopasowania obsady do wydarzenia.'),
        'sprzet': dict(model=Equipment, form=EquipmentForm, lista=_sprzet, tytul='Sprzęt', jeden='sprzęt',
                       opis='Rzeczy, które zabieracie na wydarzenia.'),
        # listy własne (Faktury, Wyplaty, Zapytania) — tu tylko dodaj / zmień / usuń
        'faktury': dict(model=Invoice, form=FakturaForm, tytul='Faktury', jeden='fakturę', wroc='/rozliczenia/faktury/'),
        'wyplaty': dict(model=Payout, form=WyplataForm, tytul='Wypłaty', jeden='wypłatę', wroc='/rozliczenia/wyplaty/'),
        'zapytania': dict(model=Zapytanie, form=ZapytanieRecznieForm, tytul='Zapytania', jeden='zapytanie', wroc='/zapytania/'),
    }


def _rzecz(nazwa):
    r = _rzeczy().get(nazwa)
    if not r or (r.get('flaga') and not getattr(settings, r['flaga'])):
        raise Http404
    return r


def _obiekt(r, pk):
    return get_object_or_404(r.get('queryset', r['model'].objects.all()), pk=pk)


@staff_required
def lista(request, rzecz):
    r = _rzecz(rzecz)
    q = request.GET.get('q', '').strip()
    kolumny, wiersze = r['lista'](q)
    return render(request, 'Lista', {
        'tytul': r['tytul'], 'opis': r['opis'], 'kolumny': kolumny, 'q': q, 'linki': r.get('linki', []),
        'dodaj': {'url': f'/{rzecz}/nowy/', 'etykieta': f'Dodaj {r["jeden"]}'},
        'wiersze': [{'id': o.pk, 'komorki': k, 'wyciszony': wyc, 'zmien_url': f'/{rzecz}/{o.pk}/zmien/',
                     'usun_url': f'/{rzecz}/{o.pk}/usun/', 'akcje': r['akcje'](o) if 'akcje' in r else []}
                    for o, k, wyc in wiersze],
    })


def _formularz(request, tytul, form, wroc, usun_url=None):
    return render(request, 'Formularz', {'tytul': tytul, 'pola': pola(form), 'wroc': wroc, 'usun_url': usun_url,
                                         'bledy_ogolne': [str(e) for e in form.non_field_errors()]})


def _wroc_rzeczy(rzecz, r):
    return r.get('wroc', f'/{rzecz}/')


def _form(r, request, **kw):
    if getattr(r['form'], 'potrzebuje_uzytkownika', False):
        kw['uzytkownik'] = request.user
    if request.method == 'GET' and 'instance' not in kw and r.get('z_adresu'):  # np. /kontakty/nowy/?organizator=5
        kw['initial'] = {pole: request.GET[p] for p, pole in r['z_adresu'].items() if request.GET.get(p, '').isdigit()}
    return r['form'](dane(request) if request.method == 'POST' else None, **kw)


@staff_required
def dodaj(request, rzecz):
    r = _rzecz(rzecz)
    form = _form(r, request)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        messages.success(request, r['po_dodaniu'](request, obj) if 'po_dodaniu' in r else f'Dodano: {obj}.')
        return redirect(_wroc_rzeczy(rzecz, r))
    return _formularz(request, f'Dodaj {r["jeden"]}', form, _wroc_rzeczy(rzecz, r))


@staff_required
def zmien(request, rzecz, pk):
    r = _rzecz(rzecz)
    obj = _obiekt(r, pk)
    if rzecz == 'osoby' and obj.role == Role.OWNER and request.user.role != Role.OWNER:
        raise Http404  # koordynator nie zmienia kont właściciela
    if rzecz == 'wyplaty' and obj.status != PayoutStatus.TO_APPROVE:
        messages.error(request, 'Zatwierdzonej wypłaty nie zmieniamy — zostaje w historii rozliczeń.')
        return redirect(_wroc_rzeczy(rzecz, r))
    form = _form(r, request, instance=obj)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Zapisano: {obj}.')
        return redirect(_wroc_rzeczy(rzecz, r))
    return _formularz(request, f'Zmień: {obj}', form, _wroc_rzeczy(rzecz, r), f'/{rzecz}/{pk}/usun/')


def _usun(request, obj, wroc):
    """GET → skutek (JSON dla okna potwierdzenia), POST → usuń albo akcja zastępcza (archiwizacja)."""
    if request.method == 'GET':
        return JsonResponse({'nazwa': str(obj), **usuwanie.ocen(obj)})
    if request.method != 'POST':
        return HttpResponseNotAllowed(['GET', 'POST'])
    akcja, nazwa = dane(request).get('zamiast'), str(obj)
    try:
        if akcja:
            usuwanie.wykonaj_zamiast(obj, akcja)
            messages.success(request, f'Gotowe: {nazwa}.')
        else:
            usuwanie.usun(obj)
            messages.success(request, f'Usunięto: {nazwa}.')
    except usuwanie.Zablokowane as e:
        messages.error(request, str(e))
    return redirect(wroc)


@staff_required
def usun(request, rzecz, pk):
    r = _rzecz(rzecz)
    obj = _obiekt(r, pk)
    if rzecz == 'osoby' and (obj == request.user or (obj.role == Role.OWNER and request.user.role != Role.OWNER)):
        raise Http404  # nie usuwasz siebie ani (jako koordynator) właściciela
    return _usun(request, obj, _wroc_rzeczy(rzecz, r))


# ── Wydarzenia ───────────────────────────────────────────────────────────────────────────────────────────

@staff_required
def wydarzenia(request):
    widok = request.GET.get('widok', 'nadchodzace')
    q = request.GET.get('q', '').strip()
    qs = Event.objects.select_related('organizer').prefetch_related('assignments__team', 'assignments__animator')
    teraz = timezone.now()
    if widok == 'nadchodzace':
        qs = qs.filter(end__gte=teraz).exclude(status=EventStatus.CANCELLED).order_by('start')
    elif widok == 'bez_obsady':
        qs = [e for e in qs.filter(end__gte=teraz).exclude(status=EventStatus.CANCELLED).order_by('start') if e.is_unstaffed]
    elif widok == 'minione':
        qs = qs.filter(end__lt=teraz).order_by('-start')
    else:
        qs = qs.filter(status=EventStatus.CANCELLED).order_by('-start')
    if q and not isinstance(qs, list):
        qs = qs.filter(Q(title__icontains=q) | Q(organizer__name__icontains=q) | Q(city__icontains=q))
    return render(request, 'Wydarzenia', {'widok': widok, 'q': q, 'wydarzenia': [wydarzenie_wiersz(e) for e in list(qs)[:200]]})


@staff_required
def wydarzenie_dodaj(request):
    from apps.zapytania.models import StatusZapytania, Zapytanie
    from apps.zapytania.services import podpowiedz_wydarzenia
    zap = Zapytanie.objects.filter(pk=request.GET.get('zapytanie')).first() if request.GET.get('zapytanie', '').isdigit() else None
    poczatek = podpowiedz_wydarzenia(zap) if zap else {'organizer': request.GET.get('organizator')}
    form = EventForm(dane(request) if request.method == 'POST' else None, initial=poczatek)
    if request.method == 'POST' and form.is_valid():
        e = form.save(commit=False)
        e.created_by = request.user
        e.save()
        form.save_m2m()
        event_services.recompute_status(e)
        if zap:
            zap.wydarzenie, zap.status = e, StatusZapytania.WYDARZENIE
            zap.save(update_fields=['wydarzenie', 'status'])
        messages.success(request, 'Dodano wydarzenie — teraz zaproponuj obsadę.')
        return redirect(f'/wydarzenia/{e.pk}/')
    return _formularz(request, 'Nowe wydarzenie z zapytania' if zap else 'Nowe wydarzenie', form, '/zapytania/' if zap else '/wydarzenia/')


@staff_required
def wydarzenie_zmien(request, pk):
    e = get_object_or_404(Event, pk=pk)
    form = EventForm(dane(request) if request.method == 'POST' else None, instance=e)
    if request.method == 'POST' and form.is_valid():
        form.save()
        event_services.recompute_status(e)
        messages.success(request, 'Zapisano zmiany.')
        return redirect(f'/wydarzenia/{pk}/')
    return _formularz(request, f'Zmień: {e.title}', form, f'/wydarzenia/{pk}/', f'/wydarzenia/{pk}/usun/')


@staff_required
def wydarzenie_usun(request, pk):
    return _usun(request, get_object_or_404(Event, pk=pk), '/wydarzenia/')


@staff_required
def wydarzenie(request, pk):
    e = get_object_or_404(Event.objects.select_related('organizer').prefetch_related(
        'assignments__team__memberships__animator', 'assignments__animator', 'assignments__checkins',
        'equipment__equipment', 'required_skills'), pk=pk)
    obecnosc_widoczna = e.start - timedelta(minutes=settings.MELDUNEK_PRZED_MIN) <= timezone.now()
    raport = getattr(e, 'report', None)
    return render(request, 'Wydarzenie', {
        'w': {**wydarzenie_wiersz(e), 'miejsce': ', '.join(x for x in (e.venue_name, e.address, e.city) if x),
              'uczestnicy': e.kids_count, 'cena': _zl(e.price_net) if e.price_net is not None else None,
              'notatka_organizatora': e.organizer_note, 'notatka_wewnetrzna': e.internal_note,
              'umiejetnosci': [s.name for s in e.required_skills.all()], 'organizator_id': e.organizer_id,
              'odwolane': e.status == EventStatus.CANCELLED,
              'zakonczone': e.end <= timezone.now() or e.status in (EventStatus.DONE, EventStatus.SETTLED)},
        'przydzialy': [{
            'id': a.pk, 'kto': str(a.team or a.animator), 'kolor': a.team.color if a.team else None,
            'status': a.status, 'status_nazwa': a.get_status_display(), 'wsparcie': a.is_support,
            'odpowiedz_do': timezone.localtime(a.respond_by).isoformat(), 'przypomnienia': a.reminders_sent,
            'stawka': str(a.fee) if a.fee is not None else '',
            'obecnosc': [{'kto': str(u), 'meldunek': timezone.localtime(at).isoformat() if at else None}
                         for u, at in a.obecnosc()]
                        if obecnosc_widoczna and a.status == AssignmentStatus.ACCEPTED else None,
        } for a in e.assignments.all() if a.status != AssignmentStatus.CANCELLED],
        'do_wyboru': {
            'zespoly': [{'id': t.pk, 'nazwa': t.name} for t in Team.objects.filter(is_active=True)],
            'osoby': [{'id': u.pk, 'nazwa': str(u)} for u in User.objects.filter(role=Role.ANIMATOR, is_active=True).order_by('display_name')],
            'sprzet': [{'id': q.pk, 'nazwa': q.name} for q in Equipment.objects.all()],
        },
        'sprzet': [{'id': b.pk, 'nazwa': b.equipment.name, 'ilosc': b.qty} for b in e.equipment.all()],
        'wiadomosci': [{'id': m.pk, 'kto': m.kto, 'tresc': m.body, 'kiedy': m.created_at.isoformat(),
                        'dla_wszystkich': m.audience == MessageAudience.ALL} for m in e.messages.select_related('author', 'portal_author__organizer')],
        'raport': {'zlozony': raport.submitted_at.isoformat() if raport.submitted_at else None,
                   'uczestnicy': raport.kids_actual, 'dobrze': raport.went_well, 'problemy': raport.issues,
                   'nastroj': raport.client_mood} if raport else None,
    })


def _komunikat_bledu(request, exc):
    messages.error(request, '; '.join(exc.messages))


@staff_required
def wydarzenie_zaproponuj(request, pk):
    _post_only(request)
    e = get_object_or_404(Event, pk=pk)
    d = dane(request)
    try:
        event_services.propose_assignment(e, team_id=d.get('team_id') or None, animator_id=d.get('animator_id') or None,
                                          proposed_by=request.user)
        messages.success(request, 'Wysłano propozycję — czekamy na odpowiedź.')
    except ValidationError as exc:
        _komunikat_bledu(request, exc)
    return redirect(_wroc(request, d, f'/wydarzenia/{pk}/'))


@staff_required
def przydzial_akcja(request, pk, akcja):
    _post_only(request)
    a = get_object_or_404(Assignment.objects.select_related('event'), pk=pk)
    try:
        if akcja == 'przyjmij':
            event_services.accept_assignment(a)
            ActivityLog.objects.create(actor=request.user, verb='confirmed', event=a.event, target_repr=str(a))
            messages.success(request, f'Potwierdzono: {a.team or a.animator}.')
        elif akcja == 'przypomnij':
            a.reminders_sent += 1
            a.save(update_fields=['reminders_sent'])
            ActivityLog.objects.create(actor=request.user, verb='reminded', event=a.event, target_repr=str(a))
            messages.success(request, 'Zapisano przypomnienie.')
        elif akcja == 'stawka':
            from decimal import Decimal, InvalidOperation
            try:
                kwota = Decimal(str(dane(request).get('stawka', '')).replace(',', '.'))
            except InvalidOperation:
                kwota = None
            if kwota is None or kwota < 0 or kwota > 100000:
                messages.error(request, 'Podaj stawkę w złotych (liczba, 0 lub więcej).')
            else:
                a.fee = kwota.quantize(Decimal('0.01'))
                a.save(update_fields=['fee'])
                messages.success(request, f'Stawka dla {a.team or a.animator}: {a.fee} zł.')
        elif akcja == 'zdejmij':
            event_services.cancel_assignment(a.event, a.pk)
            messages.success(request, f'Zdjęto z obsady: {a.team or a.animator}.')
        else:
            raise Http404
    except ValidationError as exc:
        _komunikat_bledu(request, exc)
    return redirect(_wroc(request, dane(request), f'/wydarzenia/{a.event_id}/'))


@staff_required
def wydarzenie_sprzet(request, pk):
    _post_only(request)
    e = get_object_or_404(Event, pk=pk)
    d = dane(request)
    if d.get('usun'):
        EquipmentBooking.objects.filter(event=e, pk=d['usun']).delete()
    else:
        q = get_object_or_404(Equipment, pk=d.get('equipment_id'))
        try:
            ile = max(1, min(int(d.get('qty') or 1), q.total_qty))
        except (TypeError, ValueError):
            ile = 1
        b, nowe = EquipmentBooking.objects.get_or_create(event=e, equipment=q, defaults={'qty': ile})
        if not nowe:  # ten sam sprzęt drugi raz = zmiana ilości
            b.qty = ile
            b.save(update_fields=['qty'])
    return redirect(f'/wydarzenia/{pk}/')


@staff_required
def wydarzenie_wiadomosc(request, pk):
    _post_only(request)
    e = get_object_or_404(Event, pk=pk)
    d = dane(request)
    if d.get('usun'):
        Message.objects.filter(event=e, pk=d['usun']).delete()
        return redirect(f'/wydarzenia/{pk}/')
    tresc = (d.get('tresc') or '').strip()
    if tresc:
        m = Message.objects.create(event=e, author=request.user, body=tresc[:2000],
                                   audience=MessageAudience.ALL if d.get('dla_wszystkich') else MessageAudience.INTERNAL)
        if m.audience == MessageAudience.ALL and (n := portal.powiadom_hotel(request, m)):
            messages.success(request, f'Wysłano. Hotel dostał powiadomienie mailem ({n}).')
    return redirect(f'/wydarzenia/{pk}/')


@staff_required
def kontakt_link(request, pk):
    _post_only(request)
    if not settings.PORTAL_ORGANIZATORA:
        raise Http404
    o = get_object_or_404(OsobaOrganizatora.objects.select_related('organizer'), pk=pk)
    co = 'zaproszenie' if o.ostatnio is None else 'link'
    if portal.wyslij_link(request, o):
        messages.success(request, f'Wysłano {co} do portalu: {o.email}.')
    else:
        messages.error(request, f'Link do {o.email} wyszedł przed chwilą — sprawdźcie pocztę (także spam).')
    return redirect('/kontakty/')


# ── Kalendarz, tablica przydziałów ─────────────────────────────────────────────────────────────────────

def _wydarzenia_kalendarza(od, do, zespol):
    qs = Event.objects.filter(start__date__gte=od, start__date__lte=do).exclude(
        status=EventStatus.CANCELLED).select_related('organizer').prefetch_related('assignments__team', 'assignments__animator')
    return (qs.filter(assignments__team__slug=zespol).distinct() if zespol else qs).order_by('start')


def _zespoly_filtru():
    return [{'slug': t.slug, 'nazwa': t.name, 'kolor': t.color} for t in Team.objects.filter(is_active=True)]


LATA_KALENDARZA = range(2000, 2101)  # poza zakresem = dziś (rok 9999 + 7 dni = OverflowError → 500)


@staff_required
def kalendarz(request):
    zespol = request.GET.get('zespol', '')
    if request.GET.get('widok') == 'tydzien':
        return _kalendarz_tydzien(request, zespol)
    dzis = timezone.localdate()
    try:
        rok, mies = int(request.GET.get('rok', dzis.year)), int(request.GET.get('miesiac', dzis.month))
        date(rok, mies, 1)
        if rok not in LATA_KALENDARZA:
            raise ValueError
    except ValueError:
        rok, mies = dzis.year, dzis.month
    tygodnie = calendar.Calendar(firstweekday=0).monthdatescalendar(rok, mies)
    dni = {}
    for e in _wydarzenia_kalendarza(tygodnie[0][0], tygodnie[-1][-1], zespol):
        dni.setdefault(timezone.localtime(e.start).date(), []).append(wydarzenie_wiersz(e))
    poprz = date(rok, mies, 1) - timedelta(days=1)
    nast = (date(rok, mies, 28) + timedelta(days=7)).replace(day=1)
    return render(request, 'Kalendarz', {
        'rok': rok, 'miesiac': mies, 'zespol': zespol,
        'tygodnie': [[{'data': d.isoformat(), 'w_miesiacu': d.month == mies, 'dzis': d == dzis,
                       'wydarzenia': dni.get(d, [])} for d in t] for t in tygodnie],
        'poprzedni': {'rok': poprz.year, 'miesiac': poprz.month}, 'nastepny': {'rok': nast.year, 'miesiac': nast.month},
        'zespoly': _zespoly_filtru(),
    })


def _kalendarz_tydzien(request, zespol):
    dzis = timezone.localdate()
    try:
        od = date.fromisoformat(request.GET.get('od', ''))
        if od.year not in LATA_KALENDARZA:
            raise ValueError
    except ValueError:
        od = dzis
    od -= timedelta(days=od.weekday())
    dni = [od + timedelta(days=i) for i in range(7)]
    wg_dnia = {d: [] for d in dni}
    for e in _wydarzenia_kalendarza(dni[0], dni[-1], zespol):
        start, koniec = timezone.localtime(e.start), timezone.localtime(e.end)
        wg_dnia[start.date()].append((start, koniec, wydarzenie_wiersz(e)))
    h0, h1 = settings.DAY_START_HOUR, settings.DAY_END_HOUR
    teraz = timezone.localtime()
    return render(request, 'KalendarzTydzien', {
        'od': od.isoformat(), 'zespol': zespol, 'godziny': [h0, h1],
        'dni': [{'data': d.isoformat(), 'dzis': d == dzis, 'wydarzenia': queries.tydzien_bloki(wg_dnia[d], h0, h1)} for d in dni],
        'teraz': round((teraz.hour + teraz.minute / 60 - h0) / (h1 - h0) * 100, 2)
                 if od <= dzis <= dni[-1] and h0 <= teraz.hour < h1 else None,
        'poprzedni': (od - timedelta(days=7)).isoformat(), 'nastepny': (od + timedelta(days=7)).isoformat(),
        'zespoly': _zespoly_filtru(),
    })


@staff_required
def tablica(request):
    try:
        dzien = datetime.strptime(request.GET['dzien'], '%Y-%m-%d').date()
    except (KeyError, ValueError):
        dzien = timezone.localdate()
    os = queries.timeline_lanes(dzien)
    aktywne = Event.objects.exclude(status__in=[EventStatus.CANCELLED, EventStatus.SETTLED]).filter(
        end__gte=timezone.now() - timedelta(days=14)).select_related('organizer').prefetch_related(
        'assignments__team', 'assignments__animator').order_by('start')
    kolumny = {s: [] for s in (EventStatus.UNSTAFFED, EventStatus.PROPOSED, EventStatus.CONFIRMED, EventStatus.DONE)}
    for e in aktywne:
        kolumna = EventStatus.UNSTAFFED if e.status == EventStatus.DRAFT else e.status
        if kolumna in kolumny:
            kolumny[kolumna].append(wydarzenie_wiersz(e))
    return render(request, 'Tablica', {
        'dzien': dzien.isoformat(), 'poprzedni': (dzien - timedelta(days=1)).isoformat(),
        'nastepny': (dzien + timedelta(days=1)).isoformat(), 'dzis': timezone.localdate().isoformat(),
        'godziny': [os['day_start'], os['day_end']], 'teraz': float(os['now_pct']) if os['now_pct'] else None,
        'tory': [{'zespol': l['team'].name, 'kolor': l['team'].color, 'bloki': [
            {'id': b['assignment'].event_id, 'tytul': b['assignment'].event.title, 'status': b['assignment'].get_status_display(),
             'potwierdzony': b['assignment'].status == AssignmentStatus.ACCEPTED,
             'lewo': float(b['left']), 'szerokosc': float(b['width'])} for b in l['blocks']]} for l in os['lanes']],
        'bez_obsady_os': [{'id': b['event'].pk, 'tytul': b['event'].title, 'lewo': float(b['left']),
                           'szerokosc': float(b['width'])} for b in os['unstaffed_blocks']],
        'kolumny': [{'status': s, 'nazwa': EventStatus(s).label, 'wydarzenia': w} for s, w in kolumny.items()],
        'zespoly': [{'id': t.pk, 'nazwa': t.name} for t in Team.objects.filter(is_active=True)],
    })


# ── Rozliczenia ─────────────────────────────────────────────────────────────────────────────────────────

@staff_required
def faktury(request):
    status = request.GET.get('status', '')
    qs = Invoice.objects.select_related('organizer').prefetch_related('events').order_by('-pk')
    if status:
        qs = qs.filter(status=status)
    do_wyst = Invoice.objects.filter(status__in=[InvoiceStatus.WAITING_REPORT, InvoiceStatus.TO_ISSUE])
    po_terminie = [i for i in Invoice.objects.filter(status=InvoiceStatus.ISSUED) if i.overdue_days > 0]
    od = timezone.localdate().replace(day=1)
    return render(request, 'Faktury', {
        'status': status, 'statusy': [{'wartosc': s.value, 'nazwa': s.label} for s in InvoiceStatus],
        'kpi': {'do_wystawienia': _zl(sum(i.amount_net for i in do_wyst)), 'po_terminie': len(po_terminie),
                'po_terminie_kwota': _zl(sum(i.amount_net for i in po_terminie)),
                'wyplaty_do_akceptacji': Payout.objects.filter(status=PayoutStatus.TO_APPROVE).count(),
                'wplywy_miesiac': _zl(sum(i.amount_net for i in Invoice.objects.filter(status=InvoiceStatus.PAID, paid_at__gte=od)))},
        'faktury': [{
            'id': i.pk, 'numer': i.number or '—', 'organizator': str(i.organizer), 'kwota': _zl(i.amount_net),
            'status': i.status, 'status_nazwa': i.get_status_display(), 'po_terminie': i.overdue_days,
            'termin': i.due_date.isoformat() if i.due_date else None,
            'wydarzenia': [{'id': e.pk, 'tytul': e.title} for e in i.events.all()],
        } for i in qs[:300]],
    })


@staff_required
def faktura_akcja(request, pk, akcja):
    _post_only(request)
    i = get_object_or_404(Invoice, pk=pk)
    if akcja == 'wystaw' and i.status == InvoiceStatus.TO_ISSUE:
        i.status, i.issue_date = InvoiceStatus.ISSUED, timezone.localdate()
        i.number = i.number or f'FV/{i.issue_date:%Y}/{i.pk:03d}'
        i.due_date = i.due_date or i.issue_date + timedelta(days=14)
        i.save()
        messages.success(request, f'Wystawiono {i.number}.')
    elif akcja == 'przypomnij' and i.status == InvoiceStatus.ISSUED:
        if billing_services.send_invoice_reminder(i):
            messages.success(request, f'Wysłano przypomnienie do {i.organizer.email}.')
        else:
            messages.error(request, f'{i.organizer} nie ma adresu e-mail — dopisz go w Organizatorach.')
    elif akcja == 'oplacona' and i.status == InvoiceStatus.ISSUED:
        i.status, i.paid_at = InvoiceStatus.PAID, timezone.localdate()
        i.save(update_fields=['status', 'paid_at'])
        messages.success(request, f'{i.number}: opłacona.')
    else:
        messages.error(request, 'Tej akcji nie da się wykonać przy obecnym statusie faktury.')
    return redirect('/rozliczenia/faktury/')


@staff_required
def wyplaty(request):
    qs = Payout.objects.select_related('team', 'animator', 'approved_by').prefetch_related('lines')
    return render(request, 'Wyplaty', {'wyplaty': [{
        'id': p.pk, 'kto': str(p.team or p.animator), 'miesiac': p.period_month.isoformat(),
        'kwota': _zl(p.amount), 'zlecen': p.lines.count(),
        'status': p.status, 'status_nazwa': p.get_status_display(), 'zatwierdzil': str(p.approved_by or ''),
    } for p in qs[:300]]})


@staff_required
def wyplata_akcja(request, pk, akcja):
    _post_only(request)
    p = get_object_or_404(Payout, pk=pk)
    if akcja == 'zatwierdz' and p.status == PayoutStatus.TO_APPROVE:
        p.status, p.approved_by = PayoutStatus.APPROVED, request.user
        p.save(update_fields=['status', 'approved_by'])
        messages.success(request, f'Zatwierdzono wypłatę: {p.team or p.animator}.')
    elif akcja == 'wyplacona' and p.status == PayoutStatus.APPROVED:
        p.status, p.paid_at = PayoutStatus.PAID, timezone.localdate()
        p.save(update_fields=['status', 'paid_at'])
        messages.success(request, f'Wypłacono: {p.team or p.animator}.')
    else:
        messages.error(request, 'Tej akcji nie da się wykonać przy obecnym statusie wypłaty.')
    return redirect('/rozliczenia/wyplaty/')
