"""Zapytania agregujące pod Pulpit/Tablicę — trzymane osobno od views.py,
żeby widoki tylko orkiestrowały (patrz CLAUDE.md, "funkcja robi jedno")."""
from datetime import timedelta

from django.conf import settings
from django.db.models import Sum
from django.utils import timezone

from apps.billing.models import Invoice, InvoiceStatus
from apps.comms.models import ActivityLog
from apps.events.models import Assignment, AssignmentStatus, Event, EventStatus


def today_events(today=None):
    today = today or timezone.localdate()
    return Event.objects.filter(start__date=today).exclude(status=EventStatus.CANCELLED).select_related(
        'organizer',
    ).prefetch_related('assignments__team').order_by('start')


def kpi_tiles(today=None):
    today = today or timezone.localdate()
    now = timezone.now()
    events = today_events(today)
    in_progress = events.filter(status=EventStatus.IN_PROGRESS).count()
    evening = events.filter(start__hour__gte=17).count()

    unstaffed = [e for e in events if e.is_unstaffed]
    next_gap = min((e.start for e in unstaffed if e.start > now), default=None)

    unconfirmed_teams = sorted({
        a.team.name for a in Assignment.objects.filter(
            event__in=events, status=AssignmentStatus.PROPOSED, team__isnull=False,
        ).select_related('team')
    })

    to_invoice = Invoice.objects.filter(status__in=[InvoiceStatus.WAITING_REPORT, InvoiceStatus.TO_ISSUE])
    to_invoice_amount = to_invoice.aggregate(total=Sum('amount_net'))['total'] or 0
    overdue_invoices = [i for i in Invoice.objects.filter(status=InvoiceStatus.ISSUED) if i.overdue_days > 0]

    return {
        'events_today': events.count(),
        'events_in_progress': in_progress,
        'events_evening': evening,
        'unstaffed_count': len(unstaffed),
        'next_gap': next_gap,
        'unconfirmed_teams': unconfirmed_teams,
        'to_invoice_amount': to_invoice_amount,
        'to_invoice_count': to_invoice.count(),
        'overdue_invoices_count': len(overdue_invoices),
    }


def attention_items():
    """„Wymaga Twojego ruchu" — sortowane po pilności (rosnąco wg czasu do problemu)."""
    now = timezone.now()
    items = []

    for a in Assignment.objects.filter(
        status=AssignmentStatus.PROPOSED, respond_by__lte=now + timedelta(hours=12),
    ).select_related('event', 'team', 'animator'):
        items.append({
            'urgency': a.respond_by,
            'kind': 'alarm' if a.respond_by <= now + timedelta(hours=4) else 'warning',
            'title': f'{a.event.title} — brak odpowiedzi',
            'meta': f'{a.team or a.animator} · termin {a.respond_by:%H:%M}',
            'action_url': f'/wydarzenia/{a.event_id}/',
        })

    for e in Event.objects.exclude(status__in=[EventStatus.CANCELLED, EventStatus.SETTLED, EventStatus.DONE]):
        if e.is_unstaffed and e.start > now:
            items.append({
                'urgency': e.start,
                'kind': 'alarm' if e.start <= now + timedelta(hours=6) else 'warning',
                'title': f'{e.title} — bez pełnej obsady',
                'meta': f'{e.staffed_count}/{e.required_animators} osób · start {e.start:%d.%m %H:%M}',
                'action_url': f'/wydarzenia/{e.id}/',
            })

    for e in Event.objects.filter(status=EventStatus.DONE):
        if e.report_overdue_days > 0:
            items.append({
                'urgency': now - timedelta(days=e.report_overdue_days),
                'kind': 'alarm',
                'title': f'{e.title} — zaległy raport ({e.report_overdue_days} dni)',
                'meta': str(e.organizer),
                'action_url': f'/wydarzenia/{e.id}/',
            })

    for i in Invoice.objects.filter(status=InvoiceStatus.ISSUED):
        if i.overdue_days > 0:
            items.append({
                'urgency': now - timedelta(days=i.overdue_days),
                'kind': 'alarm',
                'title': f'Faktura {i.number or i.pk} po terminie ({i.overdue_days} dni)',
                'meta': str(i.organizer),
                'action_url': '/rozliczenia/faktury/',
            })

    items.sort(key=lambda x: x['urgency'])
    return items


def recent_activity(limit=12):
    return ActivityLog.objects.select_related('actor', 'event')[:limit]


def timeline_lanes(day):
    """Dane do widoku 1b (oś godzinowa) — left/width w % policzone w Pythonie,
    nigdy w szablonie (patrz DJANGO_PLAN.md sekcja 5)."""
    from apps.teams.models import Team

    day_start, day_end = settings.DAY_START_HOUR, settings.DAY_END_HOUR
    span = day_end - day_start

    def pct(dt):
        dt = timezone.localtime(dt)  # godzina w Polsce, nie UTC (demo przesuwało bloki o 1–2 h)
        hour = dt.hour + dt.minute / 60
        return max(0, min(100, (hour - day_start) / span * 100))

    def pct_str(value):
        # Django lokalizuje floaty w szablonach (przecinek zamiast kropki dla
        # `LANGUAGE_CODE='pl'`), co psuje `style="width:23,5%"` jako CSS.
        # Formatujemy na string tutaj, żeby szablon dostał gotową wartość.
        return f'{value:.2f}'

    lanes = []
    for team in Team.objects.filter(is_active=True):
        blocks = []
        for a in Assignment.objects.filter(
            team=team, event__start__date=day,
        ).exclude(status=AssignmentStatus.DECLINED).select_related('event'):
            blocks.append({
                'assignment': a,
                'left': pct_str(pct(a.event.start)),
                'width': pct_str(max(pct(a.event.end) - pct(a.event.start), 2)),
            })
        lanes.append({'team': team, 'blocks': blocks})

    unstaffed = Event.objects.filter(start__date=day).exclude(status=EventStatus.CANCELLED)
    unstaffed = [e for e in unstaffed if e.is_unstaffed]
    unstaffed_blocks = [{
        'event': e, 'left': pct_str(pct(e.start)), 'width': pct_str(max(pct(e.end) - pct(e.start), 2)),
    } for e in unstaffed]

    now = timezone.now()
    now_pct = pct_str(pct(now)) if timezone.localdate() == day else None

    return {'lanes': lanes, 'unstaffed_blocks': unstaffed_blocks, 'now_pct': now_pct,
            'day_start': day_start, 'day_end': day_end}


def tydzien_bloki(wydarzenia, day_start, day_end, min_wysokosc=3.0):
    """Bloki jednego dnia do widoku tygodnia: top/height w % osi godzin day_start..day_end, tor dla nakładających się.
    wydarzenia: [(start, koniec, dane)] z godzinami LOKALNYMI (timezone.localtime). Zwraca [{**dane, top, height, tor, torow}].

    Prawa (apps/ops/tests_tydzien_laws.py):
    - 0 <= top, height >= min_wysokosc, top + height <= 100 — blok nigdy nie wychodzi poza oś;
    - 0 <= tor < torow;
    - dwa wydarzenia, które nakładają się w czasie, nigdy nie dostają tego samego toru.
    ponytail: torow = najwięcej torów w dniu (nie w grupie nakładających się) — węższe bloki przy kilku osobnych
    zbitkach; liczenie per grupa, gdy dni z wieloma zbitkami staną się nieczytelne.
    """
    span = day_end - day_start

    def pct(dt, poczatek):
        godz = 24.0 if dt.date() > poczatek.date() else dt.hour + dt.minute / 60  # po północy = koniec osi
        return max(0.0, min(100.0, (godz - day_start) / span * 100))

    tory, bloki = [], []  # tory[i] = koniec ostatniego wydarzenia na torze i
    for start, koniec, dane in sorted(wydarzenia, key=lambda w: (w[0], w[1])):
        tor = next((i for i, k in enumerate(tory) if k <= start), len(tory))
        if tor == len(tory):
            tory.append(koniec)
        tory[tor] = max(tory[tor], koniec)
        top = min(pct(start, start), 100 - min_wysokosc)
        height = max(min(pct(koniec, start), 100) - top, min_wysokosc)
        top = round(top, 2)  # height ograniczone do reszty osi PO zaokrągleniu top (osobne round() dawało 100,01 — Hypothesis)
        bloki.append({**dane, 'top': top, 'height': min(round(height, 2), round(100 - top, 2)), 'tor': tor})
    for b in bloki:
        b['torow'] = len(tory)
    return bloki

