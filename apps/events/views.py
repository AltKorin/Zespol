from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.models import Role
from apps.billing import services as billing_services
from apps.comms.models import ActivityLog, Message, MessageAudience
from apps.ops.decorators import staff_required

from . import services
from .forms import EventForm, EventReportForm
from .models import Assignment, Event, EventReport


@login_required
def detail(request, pk):
    event = get_object_or_404(
        Event.objects.select_related('organizer').prefetch_related(
            'assignments__team', 'assignments__animator', 'equipment__equipment',
        ),
        pk=pk,
    )
    is_staff_role = request.user.role in (Role.OWNER, Role.COORDINATOR)
    messages_qs = event.messages.select_related('author')
    if request.user.role == Role.ORGANIZER:
        messages_qs = messages_qs.filter(audience=MessageAudience.ALL)
    context = {
        'event': event,
        'messages_thread': messages_qs,
        'is_staff_role': is_staff_role,
        'report': getattr(event, 'report', None),
    }
    if is_staff_role:
        context.update(_assignable_context())
    return render(request, 'events/detail.html', context)


def _assignable_context():
    """Zespoły i animatorzy do wyboru w formularzu przydziału na stronie
    wydarzenia — patrz partials/_event_assignments.html.

    Wołane wyłącznie z widoków @staff_required, więc `is_staff_role=True` na
    stałe — bez tego partial po każdym swapie HTMX tracił `is_staff_role` z
    kontekstu i chował CAŁY pasek akcji (dodawanie/usuwanie/akceptacja),
    wyglądając jakby przydział „się zaciął"."""
    from apps.accounts.models import Role, User
    from apps.teams.models import Team

    return {
        'is_staff_role': True,
        'assignable_teams': Team.objects.filter(is_active=True),
        'assignable_animators': User.objects.filter(role=Role.ANIMATOR).order_by('display_name'),
    }


@staff_required
def assign(request, pk):
    if request.method != 'POST':
        return HttpResponseBadRequest()
    event = get_object_or_404(Event, pk=pk)
    try:
        services.propose_assignment(
            event,
            team_id=request.POST.get('team_id'),
            animator_id=request.POST.get('animator_id'),
            proposed_by=request.user,
        )
    except ValidationError as exc:
        return render(request, 'partials/_toast.html', {'level': 'error', 'message': '; '.join(exc.messages)})
    event.refresh_from_db()
    return render(request, 'partials/_event_assignments.html', {'event': event, **_assignable_context()})


@staff_required
def unassign_from_detail(request, pk, aid):
    if request.method != 'POST':
        return HttpResponseBadRequest()
    event = get_object_or_404(Event, pk=pk)
    services.cancel_assignment(event, aid)
    event.refresh_from_db()
    return render(request, 'partials/_event_assignments.html', {'event': event, **_assignable_context()})


@staff_required
def create(request):
    if request.method == 'POST':
        form = EventForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()
            form.save_m2m()
            services.recompute_status(event)
            return redirect('events:detail', pk=event.pk)
    else:
        form = EventForm()
    return render(request, 'events/form.html', {'form': form})


@login_required
def accept_assignment(request, pk):
    """Animator przyjmuje własne zlecenie (`/moje/`, przycisk „Biorę")."""
    if request.method != 'POST':
        return HttpResponseBadRequest()
    assignment = get_object_or_404(Assignment, pk=pk)
    try:
        services.accept_assignment(assignment)
    except ValidationError as exc:
        return render(request, 'partials/_toast.html', {'level': 'error', 'message': '; '.join(exc.messages)})
    ActivityLog.objects.create(actor=request.user, verb='confirmed', event=assignment.event, target_repr=str(assignment))
    return render(request, 'mobile/_proposal_result.html', {'accepted': True})


@login_required
def decline_assignment(request, pk):
    """Animator odrzuca własne zlecenie (`/moje/`, przycisk „Nie mogę")."""
    if request.method != 'POST':
        return HttpResponseBadRequest()
    assignment = get_object_or_404(Assignment, pk=pk)
    services.decline_assignment(assignment)
    ActivityLog.objects.create(actor=request.user, verb='declined', event=assignment.event, target_repr=str(assignment))
    return render(request, 'mobile/_proposal_result.html', {'accepted': False})


@staff_required
def accept_assignment_staff(request, pk):
    """Właściciel/koordynator przyjmuje w imieniu zespołu — strona wydarzenia
    (patrz tabela uprawnień w DJANGO_PLAN.md: „Przyjęcie ... za zespół")."""
    if request.method != 'POST':
        return HttpResponseBadRequest()
    assignment = get_object_or_404(Assignment, pk=pk)
    try:
        services.accept_assignment(assignment)
    except ValidationError as exc:
        return render(request, 'partials/_toast.html', {'level': 'error', 'message': '; '.join(exc.messages)})
    ActivityLog.objects.create(actor=request.user, verb='confirmed', event=assignment.event, target_repr=str(assignment))
    event = assignment.event
    return render(request, 'partials/_event_assignments.html', {'event': event, **_assignable_context()})


@staff_required
def remind_assignment(request, pk):
    if request.method != 'POST':
        return HttpResponseBadRequest()
    assignment = get_object_or_404(Assignment, pk=pk)
    assignment.reminders_sent += 1
    assignment.save(update_fields=['reminders_sent'])
    return render(request, 'partials/_board_card.html', {'event': assignment.event})


@login_required
def checkin(request, pk):
    if request.method != 'POST':
        return HttpResponseBadRequest()
    event = get_object_or_404(Event, pk=pk)
    assignment = services.resolve_my_assignment(request.user, event)
    if assignment:
        assignment.checkins.create(
            lat=request.POST.get('lat') or None, lng=request.POST.get('lng') or None,
        )
        ActivityLog.objects.create(actor=request.user, verb='checked_in', event=event, target_repr=str(request.user))
    return render(request, 'mobile/_shift_card.html', {'assignment': assignment, 'event': event})


@login_required
def submit_report(request, pk):
    event = get_object_or_404(Event, pk=pk)
    report, _ = EventReport.objects.get_or_create(
        event=event, defaults={'due_at': event.end + timezone.timedelta(hours=24)},
    )
    if request.method == 'POST':
        form = EventReportForm(request.POST, instance=report)
        if form.is_valid():
            report = form.save(commit=False)
            report.author = request.user
            report.submitted_at = timezone.now()
            report.save()
            billing_services.ensure_invoice_for_event(event)
            billing_services.mark_report_submitted_effects(event)
            services.recompute_status(event)
            return redirect('mobile:my_shifts')
    else:
        form = EventReportForm(instance=report)
    return render(request, 'mobile/report_form.html', {'form': form, 'event': event})


@login_required
def post_message(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if request.method == 'POST':
        body = request.POST.get('body', '').strip()
        audience = MessageAudience.ALL if request.POST.get('audience') == 'all' else MessageAudience.INTERNAL
        if body:
            Message.objects.create(event=event, author=request.user, body=body, audience=audience)
    messages_qs = event.messages.select_related('author')
    return render(request, 'partials/_message_thread.html', {'messages_thread': messages_qs, 'event': event})
