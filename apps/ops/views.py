import calendar
from datetime import date, datetime, timedelta

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from inertia import render as inertia_render

from apps.accounts.models import Role
from apps.events import services as event_services
from apps.events.models import Event, EventStatus
from apps.teams.models import Team

from . import queries
from .decorators import staff_required


@login_required
def dashboard(request):
    if request.user.role == Role.ANIMATOR:
        return redirect('mobile:my_shifts')

    today = timezone.localdate()
    kpi = queries.kpi_tiles(today)
    return inertia_render(request, 'Pulpit', {
        'dzis': [_wydarzenie(e) for e in queries.today_events(today)],
        'kpi': {**kpi,
                'next_gap': kpi['next_gap'].isoformat() if kpi['next_gap'] else None,
                'to_invoice_amount': float(kpi['to_invoice_amount'])},
        'sprawy': lambda: [{**i, 'urgency': i['urgency'].isoformat()} for i in queries.attention_items()],
        'aktywnosc': [{
            'kto': (a.actor.display_name or a.actor.username) if a.actor else '—',
            'inicjaly': a.actor.initials if a.actor else '—',
            'co': f'{CZYNNOSCI.get(a.verb, a.verb)} {a.target_repr}',
            'kiedy': a.created_at.isoformat(),
        } for a in queries.recent_activity()],
    })


# ActivityLog.verb → zdanie na pulpicie (kod w bazie zostaje po angielsku)
CZYNNOSCI = {
    'confirmed': 'potwierdza', 'declined': 'odrzuca', 'checked_in': 'melduje się:',
    'note_added': 'dodaje notatkę:', 'reminded': 'przypomnienie:', 'escalated': 'eskalacja:',
}


def _wydarzenie(e):
    """Wiersz wydarzenia na pulpicie i w listach React."""
    return {
        'id': e.pk, 'tytul': e.title, 'rodzaj': e.get_kind_display(), 'miasto': e.city,
        'start': e.start.isoformat(), 'koniec': e.end.isoformat(),
        'status': e.status, 'status_nazwa': e.get_status_display(),
        'bez_obsady': e.is_unstaffed, 'organizator': str(e.organizer),
        'obsada': [str(a.team or a.animator) for a in e.assignments.all()
                   if a.status not in ('cancelled', 'declined')],
    }


@login_required
def attention_list(request):
    """HTMX polling 30s (patrz base.html)."""
    return render(request, 'partials/_attention_list.html', {'attention': queries.attention_items()})


@staff_required
def calendar_month(request):
    today = timezone.localdate()
    year = int(request.GET.get('year', today.year))
    month = int(request.GET.get('month', today.month))
    team_filter = request.GET.get('team', '')

    cal = calendar.Calendar(firstweekday=0)
    weeks = cal.monthdatescalendar(year, month)

    events = Event.objects.filter(
        start__date__gte=weeks[0][0], start__date__lte=weeks[-1][-1],
    ).exclude(status=EventStatus.CANCELLED).select_related('organizer').prefetch_related('assignments__team')
    if team_filter:
        events = events.filter(assignments__team__slug=team_filter).distinct()

    events_by_day = {}
    for e in events:
        events_by_day.setdefault(e.start.date(), []).append(e)

    day_rows = [
        [{'date': d, 'in_month': d.month == month, 'is_today': d == today, 'events': events_by_day.get(d, [])}
         for d in week]
        for week in weeks
    ]

    prev_month = (date(year, month, 1) - timedelta(days=1))
    next_month = (date(year, month, 28) + timedelta(days=7)).replace(day=1)

    return render(request, 'ops/calendar_month.html', {
        'day_rows': day_rows,
        'month_name': date(year, month, 1).strftime('%B %Y'),
        'events_count': events.count(),
        'unstaffed_count': len([e for e in events if e.is_unstaffed]),
        'teams': Team.objects.filter(is_active=True),
        'active_team': team_filter,
        'prev_month': {'year': prev_month.year, 'month': prev_month.month},
        'next_month': {'year': next_month.year, 'month': next_month.month},
    })


@staff_required
def board_kanban(request):
    events = Event.objects.exclude(status__in=[EventStatus.CANCELLED, EventStatus.SETTLED]).select_related(
        'organizer',
    ).prefetch_related('assignments__team', 'assignments__animator')

    columns = {
        EventStatus.UNSTAFFED: [], EventStatus.PROPOSED: [], EventStatus.CONFIRMED: [],
        EventStatus.DONE: [],
    }
    for e in events:
        bucket = e.status if e.status in columns else (
            EventStatus.UNSTAFFED if e.status == EventStatus.DRAFT else None
        )
        if bucket:
            columns[bucket].append(e)

    today = timezone.localdate()
    teams = list(Team.objects.filter(is_active=True).prefetch_related('memberships__animator'))
    for team in teams:
        team.utilization_today = round(team.utilization(today) * 100)

    return render(request, 'ops/board_kanban.html', {'columns': columns, 'teams': teams})


@staff_required
def board_timeline(request):
    day_str = request.GET.get('date')
    day = datetime.strptime(day_str, '%Y-%m-%d').date() if day_str else timezone.localdate()
    data = queries.timeline_lanes(day)
    events_today = queries.today_events(day)

    return render(request, 'ops/board_timeline.html', {
        **data,
        'day': day,
        'prev_day': day - timedelta(days=1),
        'next_day': day + timedelta(days=1),
        'today': timezone.localdate(),
        'events_count': events_today.count(),
        'unstaffed_count': len([e for e in events_today if e.is_unstaffed]),
        'now': timezone.now(),
    })


@staff_required
def assign_team(request, pk):
    """Drop target — kanban i oś godzinowa. POST: team_id lub animator_id."""
    if request.method != 'POST':
        return HttpResponseBadRequest()
    event = get_object_or_404(Event, pk=pk)
    try:
        event_services.propose_assignment(
            event,
            team_id=request.POST.get('team_id'),
            animator_id=request.POST.get('animator_id'),
            proposed_by=request.user,
        )
    except ValidationError as exc:
        return render(request, 'partials/_toast.html', {'level': 'error', 'message': '; '.join(exc.messages)})
    event.refresh_from_db()
    return render(request, 'partials/_board_card.html', {'event': event})


@staff_required
def unassign(request, pk, aid):
    if request.method != 'POST':
        return HttpResponseBadRequest()
    event = get_object_or_404(Event, pk=pk)
    event_services.cancel_assignment(event, aid)
    event.refresh_from_db()
    return render(request, 'partials/_board_card.html', {'event': event})
