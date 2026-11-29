"""R3 — drabinka przypomnień. Wołane z cron (patrz cron/crontab), nigdy z Celery.

ponytail: brak integracji SMS (SMSAPI/Twilio — DJANGO_PLAN.md sekcja 9 zostawia
to jako decyzję właściciela). `Notification.channel='sms'` zapisuje się jak
wysłane, więc UI i logika przypomnień działają identycznie jak na produkcji —
brakuje wyłącznie realnej wysyłki. Dopiąć klucz API, gdy właściciel zdecyduje.
"""
from django.utils import timezone

from apps.events.models import AssignmentStatus

from .models import ActivityLog, Notification, NotificationChannel


def _recipients(assignment):
    if assignment.animator:
        return [assignment.animator]
    if assignment.team:
        return [m.animator for m in assignment.team.memberships.filter(left_at__isnull=True)]
    return []


def _notify(recipient, assignment, kind, channel=NotificationChannel.SMS):
    # Idempotentność: nie duplikuj tego samego przypomnienia dla tego samego przydziału.
    if Notification.objects.filter(recipient=recipient, assignment=assignment, kind=kind).exists():
        return False
    Notification.objects.create(
        recipient=recipient, event=assignment.event, assignment=assignment, kind=kind, channel=channel,
    )
    return True


def send_reminders():
    """Drabinka: T-48h i T-24h do lidera/animatora, T-6h alert do właściciela/
    koordynatorów, T-4h do wszystkich przyjętych. Idempotentne przez `kind`
    unikalny per przydział — bezpieczne do wywołania co 15 min."""
    from apps.accounts.models import Role, User

    now = timezone.now()
    sent = 0

    proposed = _pending_proposals(now)
    for assignment, hours_left, kind in proposed:
        for recipient in _recipients(assignment):
            if _notify(recipient, assignment, kind):
                sent += 1
                assignment.reminders_sent += 1
        assignment.save(update_fields=['reminders_sent'])

    owners = User.objects.filter(role__in=[Role.OWNER, Role.COORDINATOR])
    for event in _events_needing_escalation(now):
        for owner in owners:
            if _notify_event(owner, event, 'escalation', channel=NotificationChannel.INAPP):
                sent += 1
                ActivityLog.objects.create(
                    verb='escalated', event=event,
                    target_repr=f'{event} — brak obsady na 6h przed startem',
                )

    for assignment in _accepted_needing_final_reminder(now):
        for recipient in _recipients(assignment):
            if _notify(recipient, assignment, 'reminder_4h'):
                sent += 1

    return sent


def _pending_proposals(now):
    """(assignment, hours_left, kind) dla PROPOSED w oknach T-48h/T-24h przed `respond_by`."""
    from apps.events.models import Assignment

    out = []
    qs = Assignment.objects.filter(status=AssignmentStatus.PROPOSED, respond_by__gt=now).select_related(
        'event', 'animator', 'team',
    )
    for a in qs:
        hours_left = (a.respond_by - now).total_seconds() / 3600
        if hours_left <= 48:
            out.append((a, hours_left, 'reminder_48h' if hours_left > 24 else 'reminder_24h'))
    return out


def _notify_event(recipient, event, kind, channel=NotificationChannel.SMS):
    """Jak `_notify`, ale dla powiadomień o wydarzeniu bez konkretnego przydziału
    (np. eskalacja braku obsady) — dedupe po `event`, nie po `assignment`."""
    if Notification.objects.filter(recipient=recipient, event=event, assignment__isnull=True, kind=kind).exists():
        return False
    Notification.objects.create(recipient=recipient, event=event, kind=kind, channel=channel)
    return True


def _events_needing_escalation(now):
    """Wydarzenia bez pełnej obsady, którym zostało <= 6h do startu."""
    from apps.events.models import Event, EventStatus

    events = Event.objects.filter(
        start__lte=now + timezone.timedelta(hours=6), start__gt=now,
    ).exclude(status__in=[EventStatus.CONFIRMED, EventStatus.CANCELLED, EventStatus.DONE, EventStatus.SETTLED])
    return [event for event in events if event.is_unstaffed]


def _accepted_needing_final_reminder(now):
    from apps.events.models import Assignment

    return Assignment.objects.filter(
        status=AssignmentStatus.ACCEPTED,
        start__lte=now + timezone.timedelta(hours=4),
        start__gt=now,
    ).select_related('event', 'animator', 'team')
