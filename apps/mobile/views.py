"""Telefon osoby z zespołu (animator / kelner…): moje zlecenia, Biorę / Nie mogę, meldunek, raport, zespół, dostępność.
Każde zlecenie przechodzi przez moj_przydzial() — cudze zlecenie = 404, nie „cudza akcja”."""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from inertia import render

from apps.billing import services as billing_services
from apps.comms.models import ActivityLog, Message, MessageAudience
from apps.events import services as event_services
from apps.events.models import Assignment, AssignmentStatus, EventReport
from apps.panel.formularze import dane, pola
from apps.teams.models import Availability

from .forms import DostepnoscForm, RaportForm


def _moje(user):
    zespoly = user.memberships.filter(left_at__isnull=True).values_list('team_id', flat=True)
    return Assignment.objects.filter(Q(animator=user) | Q(animator__isnull=True, team_id__in=zespoly))


def moj_przydzial(user, pk):
    return get_object_or_404(_moje(user).select_related('event', 'event__organizer', 'team'), pk=pk)


def _post(request):
    if request.method != 'POST':
        raise Http404


def _karta(a):
    e = a.event
    return {
        'id': a.pk, 'tytul': e.title, 'rodzaj': e.kind_label, 'start': timezone.localtime(e.start).isoformat(),
        'koniec': timezone.localtime(e.end).isoformat(), 'miejsce': ', '.join(x for x in (e.venue_name, e.address, e.city) if x),
        'zespol': a.team.name if a.team else None, 'status': a.status, 'status_nazwa': a.get_status_display(),
        'odpowiedz_do': timezone.localtime(a.respond_by).isoformat(), 'stawka': float(a.fee) if a.fee else None,
    }


@login_required
def my_shifts(request):
    tab = request.GET.get('tab', 'dzis')
    teraz = timezone.now()
    moje = _moje(request.user).distinct().select_related('event', 'team').order_by('event__start')
    lista = {
        'dzis': moje.filter(event__start__date=timezone.localdate()),
        'tydzien': moje.filter(event__start__gte=teraz, event__start__lte=teraz + timezone.timedelta(days=7)),
        'historia': moje.filter(event__end__lt=teraz).order_by('-event__start'),
    }.get(tab) or moje.none()
    trwa = moje.filter(event__start__lte=teraz, event__end__gte=teraz, status=AssignmentStatus.ACCEPTED).first()
    zalegle = [a for a in moje.filter(status=AssignmentStatus.ACCEPTED, event__end__lt=teraz) if a.event.report_overdue_days > 0]
    od = timezone.localtime().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    miesiac = Assignment.objects.filter(animator=request.user, status=AssignmentStatus.ACCEPTED, event__start__gte=od)
    return render(request, 'Moje', {
        'tab': tab, 'trwa': _karta(trwa) if trwa else None,
        'propozycje': [_karta(a) for a in moje.filter(status=AssignmentStatus.PROPOSED, respond_by__gt=teraz)],
        'zlecenia': [_karta(a) for a in lista[:100]],
        'zalegle_raporty': [_karta(a) for a in zalegle],
        'miesiac': {'zarobek': float(sum((a.fee or 0) for a in miesiac)), 'zlecen': miesiac.count(),
                    'rozliczone': miesiac.filter(event__status='settled').count()},
    })


@login_required
def shift_detail(request, pk):
    a = moj_przydzial(request.user, pk)
    e = a.event
    meldunek = a.meldunek_dla(request.user)
    teraz = timezone.now()
    raport = getattr(e, 'report', None)
    return render(request, 'Zlecenie', {
        'z': {**_karta(a), 'organizator': str(e.organizer), 'notatka': e.organizer_note, 'uczestnicy': e.kids_count,
              'sprzet': [f'{b.equipment.name} × {b.qty}' for b in e.equipment.select_related('equipment')]},
        'meldunek': timezone.localtime(meldunek).isoformat() if meldunek else None,
        'mozna_meldowac': not meldunek and a.okno_meldunku(teraz),
        'raport': ('zlozony' if raport and raport.submitted_at else
                   'do_zlozenia' if a.status == AssignmentStatus.ACCEPTED and e.end <= teraz else None),
        'wiadomosci': [{'kto': str(m.author or '—'), 'tresc': m.body, 'kiedy': m.created_at.isoformat()}
                       for m in e.messages.select_related('author')],
    })


@login_required
def odpowiedz(request, pk, akcja):
    _post(request)
    a = moj_przydzial(request.user, pk)
    if a.status != AssignmentStatus.PROPOSED:
        messages.error(request, 'Na to zlecenie już odpowiedziano.')
        return redirect('mobile:my_shifts')
    try:
        if akcja == 'biore':
            event_services.accept_assignment(a)
            ActivityLog.objects.create(actor=request.user, verb='confirmed', event=a.event, target_repr=str(a))
            messages.success(request, f'Biorę: {a.event.title}. Do zobaczenia!')
        elif akcja == 'nie-moge':
            event_services.decline_assignment(a)
            ActivityLog.objects.create(actor=request.user, verb='declined', event=a.event, target_repr=str(a))
            messages.success(request, 'Odrzucone — koordynator dostanie informację.')
        else:
            raise Http404
    except ValidationError as exc:
        messages.error(request, '; '.join(exc.messages))
    return redirect('mobile:my_shifts')


def _wspolrzedna(v, granica):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if -granica <= v <= granica else None


@login_required
def melduje(request, pk):
    _post(request)
    a = moj_przydzial(request.user, pk)
    if a.status != AssignmentStatus.ACCEPTED:
        raise Http404
    if not a.okno_meldunku():
        n = settings.MELDUNEK_PRZED_MIN
        messages.error(request, f'Meldunek działa od {f"{n // 60} h" if n % 60 == 0 else f"{n} min"} przed startem do końca wydarzenia.')
        return redirect('mobile:shift_detail', pk=pk)
    if not a.meldunek_dla(request.user):  # idempotentne per osoba; wyścig dwóch klików łapie UniqueConstraint
        d = dane(request)
        _, nowy = a.checkins.get_or_create(animator=request.user, defaults={
            'lat': _wspolrzedna(d.get('lat'), 90), 'lng': _wspolrzedna(d.get('lng'), 180)})
        if not nowy:
            return redirect('mobile:shift_detail', pk=pk)
        ActivityLog.objects.create(actor=request.user, verb='checked_in', event=a.event, target_repr=str(request.user))
        messages.success(request, 'Zameldowano na miejscu.')
    return redirect('mobile:shift_detail', pk=pk)


@login_required
def raport(request, pk):
    a = moj_przydzial(request.user, pk)
    e = a.event
    if a.status != AssignmentStatus.ACCEPTED or e.end > timezone.now():
        messages.error(request, 'Raport składa się po wydarzeniu, z przyjętego zlecenia.')
        return redirect('mobile:shift_detail', pk=pk)
    r, _ = EventReport.objects.get_or_create(event=e, defaults={'due_at': e.end + timezone.timedelta(hours=24)})
    form = RaportForm(dane(request) if request.method == 'POST' else None, instance=r)
    if request.method == 'POST' and form.is_valid():
        r = form.save(commit=False)
        r.author, r.submitted_at = request.user, timezone.now()
        r.save()
        billing_services.ensure_invoice_for_event(e)
        billing_services.mark_report_submitted_effects(e)
        event_services.recompute_status(e)
        messages.success(request, 'Dziękujemy — raport wysłany.')
        return redirect('mobile:shift_detail', pk=pk)
    return render(request, 'Formularz', {'tytul': f'Raport: {e.title}', 'pola': pola(form), 'wroc': f'/moje/zlecenia/{pk}/',
                                         'usun_url': None, 'bledy_ogolne': []})


@login_required
def wiadomosc(request, pk):
    _post(request)
    a = moj_przydzial(request.user, pk)
    tresc = (dane(request).get('tresc') or '').strip()
    if tresc:
        Message.objects.create(event=a.event, author=request.user, body=tresc[:2000], audience=MessageAudience.INTERNAL)
    return redirect('mobile:shift_detail', pk=pk)


@login_required
def my_team(request):
    """Dzisiejsze zlecenie zespołowe: kto jest w zespole i kto już się zameldował na miejscu."""
    dzis = _moje(request.user).filter(event__start__date=timezone.localdate(), status=AssignmentStatus.ACCEPTED,
                                      team__isnull=False).select_related('team', 'event').first()
    if not dzis:
        return render(request, 'MojZespol', {'dzis': None, 'czlonkowie': []})
    obecni = dict((u.pk, at) for u, at in dzis.obecnosc())
    return render(request, 'MojZespol', {
        'dzis': _karta(dzis),
        'czlonkowie': [{'nazwa': str(m.animator), 'telefon': m.animator.phone, 'lider': m.is_lead,
                        'meldunek': timezone.localtime(obecni[m.animator_id]).isoformat() if obecni.get(m.animator_id) else None}
                       for m in dzis.team.memberships.filter(left_at__isnull=True).select_related('animator')],
    })


@login_required
def availability(request):
    return render(request, 'Dostepnosc', {'wpisy': [{
        'id': w.pk, 'od': timezone.localtime(w.start).isoformat(), 'do': timezone.localtime(w.end).isoformat(),
        'rodzaj': w.get_kind_display(), 'powod': w.reason, 'minione': w.end < timezone.now(),
    } for w in request.user.availability.order_by('-start')[:100]]})


@login_required
def dostepnosc_formularz(request, pk=None):
    w = get_object_or_404(Availability, pk=pk, animator=request.user) if pk else Availability(animator=request.user)
    form = DostepnoscForm(dane(request) if request.method == 'POST' else None, instance=w)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Zapisano — koordynator zobaczy, że Cię wtedy nie ma.')
        return redirect('mobile:availability')
    return render(request, 'Formularz', {'tytul': 'Zmień niedostępność' if pk else 'Kiedy Cię nie ma?', 'pola': pola(form),
                                         'wroc': '/moje/dostepnosc/', 'usun_url': f'/moje/dostepnosc/{pk}/usun/' if pk else None,
                                         'bledy_ogolne': []})


@login_required
def dostepnosc_usun(request, pk):
    from django.http import JsonResponse
    w = get_object_or_404(Availability, pk=pk, animator=request.user)
    if request.method == 'GET':
        return JsonResponse({'nazwa': f'{timezone.localtime(w.start):%d.%m} – {timezone.localtime(w.end):%d.%m}',
                             'mozna': True, 'tekst': 'Koordynator znów zobaczy Cię jako dostępną osobę w tym czasie.', 'zamiast': None})
    _post(request)
    w.delete()
    messages.success(request, 'Usunięto niedostępność.')
    return redirect('mobile:availability')


