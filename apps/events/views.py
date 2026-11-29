from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.billing import services as billing_services
from apps.comms.models import ActivityLog, Message, MessageAudience

from . import services
from .forms import EventReportForm
from .models import Assignment, Event, EventReport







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
