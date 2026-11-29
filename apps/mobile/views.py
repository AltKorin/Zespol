from django.contrib.auth.decorators import login_required
from django.db import models
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from apps.events import services as event_services
from apps.events.models import Assignment, AssignmentStatus


@login_required
def my_shifts(request):
    tab = request.GET.get('tab', 'today')
    now = timezone.now()
    my_team_ids = request.user.memberships.filter(left_at__isnull=True).values_list('team_id', flat=True)
    assignments = Assignment.objects.filter(
        models.Q(animator=request.user) | models.Q(animator__isnull=True, team_id__in=my_team_ids),
    ).distinct().select_related('event', 'team').order_by('event__start')

    if tab == 'today':
        assignments = assignments.filter(event__start__date=timezone.localdate())
    elif tab == 'week':
        assignments = assignments.filter(event__start__lte=now + timezone.timedelta(days=7), event__start__gte=now)
    else:  # historia
        assignments = assignments.filter(event__end__lt=now)

    current = assignments.filter(
        event__start__lte=now, event__end__gte=now, status=AssignmentStatus.ACCEPTED,
    ).first()
    proposals = assignments.filter(status=AssignmentStatus.PROPOSED)
    overdue_reports = [
        a for a in assignments.filter(status=AssignmentStatus.ACCEPTED, event__end__lt=now)
        if a.event.report_overdue_days > 0
    ]

    month_start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_assignments = Assignment.objects.filter(
        animator=request.user, status=AssignmentStatus.ACCEPTED, event__start__gte=month_start,
    )
    settled = month_assignments.filter(event__status='settled').count()

    return render(request, 'mobile/my_shifts.html', {
        'tab': tab,
        'current': current,
        'proposals': proposals,
        'assignments': assignments,
        'overdue_reports': overdue_reports,
        'wage_month': sum((a.fee or 0) for a in month_assignments),
        'settled_count': settled,
        'total_month': month_assignments.count(),
    })


@login_required
def shift_detail(request, pk):
    assignment = get_object_or_404(Assignment.objects.select_related('event', 'team'), pk=pk)
    return render(request, 'mobile/shift_detail.html', {'assignment': assignment, 'event': assignment.event})


@login_required
def my_team(request):
    now = timezone.now()
    todays_assignments = Assignment.objects.filter(
        event__start__date=timezone.localdate(), status=AssignmentStatus.ACCEPTED,
    ).select_related('team', 'event')
    assignment = next(
        (a for a in todays_assignments if event_services.resolve_my_assignment(request.user, a.event) == a),
        None,
    )
    team = assignment.team if assignment else None
    event = assignment.event if assignment else None
    member_rows = []
    if team:
        # ponytail: CheckIn jest FK'owany do Assignment zespołowego, nie do
        # konkretnej osoby — model nie rozróżnia KTO z zespołu się zameldował.
        # Status obecności pokazujemy więc na poziomie całego zespołu, nie
        # per-animator. Rozbicie na indywidualne check-iny = osobne pole
        # `CheckIn.animator`, do dodania jeśli to się okaże potrzebne.
        checked_in = assignment.checkins.order_by('at').first() if assignment else None
        for m in team.memberships.filter(left_at__isnull=True).select_related('animator'):
            if checked_in:
                status_text, status_kind = f'zameldowano {checked_in.at:%H:%M}', 'ok'
            elif event and now >= event.start:
                status_text, status_kind = 'brak zgłoszenia', 'warn'
            else:
                status_text, status_kind = '—', 'neutral'
            member_rows.append({'membership': m, 'status_text': status_text, 'status_kind': status_kind})
    messages_thread = event.messages.select_related('author') if event else []
    equipment = list(event.equipment.select_related('equipment')) if event else []
    checked_out = sum(1 for booking in equipment if booking.checked_out_at)
    equipment_progress = round(checked_out / len(equipment) * 100) if equipment else 0
    return render(request, 'mobile/my_team.html', {
        'team': team, 'event': event, 'members': member_rows, 'messages_thread': messages_thread,
        'equipment': equipment, 'equipment_progress': equipment_progress,
    })


@login_required
def availability(request):
    if request.method == 'POST':
        from apps.teams.models import Availability

        Availability.objects.create(
            animator=request.user,
            start=request.POST['start'],
            end=request.POST['end'],
            kind=request.POST.get('kind', 'off'),
            reason=request.POST.get('reason', ''),
        )
    entries = request.user.availability.all()
    return render(request, 'mobile/availability.html', {'entries': entries})
