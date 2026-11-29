"""Reguły biznesowe R1-R8 (patrz design_handoff/DJANGO_PLAN.md, sekcja 3).

Wołane z widoków HTMX i z komend cron (patrz cron/crontab) — nigdy z Celery,
ten projekt go nie ma (jak Agencja Kelnerska Kaszuby).
"""
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

from .models import Assignment, AssignmentStatus, Event, EventStatus


def resolve_my_assignment(user, event, status=AssignmentStatus.ACCEPTED):
    """Przydział „mój" dla danego wydarzenia — indywidualny (animator=user) albo
    zespołowy (animator=None, user jest aktywnym członkiem zespołu). Jedno
    miejsce, bo mobile/views.py i events/views.py muszą się zgadzać co do tego,
    co animator w ogóle widzi jako „swoje" zlecenie."""
    my_team_ids = user.memberships.filter(left_at__isnull=True).values_list('team_id', flat=True)
    return event.assignments.filter(
        models.Q(animator=user) | models.Q(animator__isnull=True, team_id__in=my_team_ids),
        status=status,
    ).first()


def propose_assignment(event, *, team_id=None, animator_id=None, proposed_by=None):
    """Tworzy przydział w stanie PROPOSED dla zespołu albo konkretnego
    animatora. Jedna funkcja, wołana i z tablicy przydziałów (drag&drop), i
    z widoku wydarzenia (ręczny dobór osoby/zespołu) — patrz DJANGO_PLAN.md
    „hx/events/<pk>/assign/"."""
    now = timezone.now()
    assignment = Assignment(
        event=event,
        team_id=team_id or None,
        animator_id=animator_id or None,
        proposed_by=proposed_by,
        respond_by=calculate_respond_by(event.start, now),
    )
    assignment.full_clean(exclude=['start', 'end'])
    assignment.save()
    recompute_status(event)
    return assignment


def cancel_assignment(event, assignment_id):
    Assignment.objects.filter(pk=assignment_id, event=event).update(status=AssignmentStatus.CANCELLED)
    recompute_status(event)


def calculate_respond_by(event_start, proposed_at):
    """R2 — termin odpowiedzi na przydział."""
    hours_until_event = (event_start - proposed_at).total_seconds() / 3600
    if hours_until_event < 6:
        return proposed_at + timedelta(minutes=45)
    return min(event_start - timedelta(hours=4), proposed_at + timedelta(hours=24))


def validate_no_collision(animator, start, end, exclude_assignment_id=None):
    """R4 — walidacja w kodzie ZANIM uderzymy w ExclusionConstraint (UX: komunikat
    zamiast surowego IntegrityError). Constraint w bazie zostaje jako twarda gwarancja."""
    qs = Assignment.objects.filter(
        animator=animator, status=AssignmentStatus.ACCEPTED, start__lt=end, end__gt=start,
    )
    if exclude_assignment_id:
        qs = qs.exclude(pk=exclude_assignment_id)
    if qs.exists():
        raise ValidationError(
            f'{animator} ma już przyjęte zlecenie w tym czasie — nie można przydzielić.'
        )
    if animator.availability.filter(kind='off', start__lt=end, end__gt=start).exists():
        raise ValidationError(f'{animator} zgłosił(a) niedostępność w tym czasie.')


@transaction.atomic
def accept_assignment(assignment):
    if assignment.animator:
        validate_no_collision(assignment.animator, assignment.start, assignment.end, exclude_assignment_id=assignment.pk)
    assignment.status = AssignmentStatus.ACCEPTED
    assignment.responded_at = timezone.now()
    assignment.save()
    recompute_status(assignment.event)


@transaction.atomic
def decline_assignment(assignment):
    assignment.status = AssignmentStatus.DECLINED
    assignment.responded_at = timezone.now()
    assignment.save()
    recompute_status(assignment.event)


def recompute_status(event):
    """R1 — status wydarzenia jest wyliczany, nigdy ustawiany ręcznie z UI."""
    if event.status == EventStatus.CANCELLED:
        return event.status

    now = timezone.now()
    report = getattr(event, 'report', None)
    invoice_paid = event.invoices.filter(status='paid').exists()

    if report and report.submitted_at and invoice_paid:
        new_status = EventStatus.SETTLED
    elif now >= event.end:
        new_status = EventStatus.DONE
    elif event.start <= now < event.end:
        new_status = EventStatus.IN_PROGRESS
    elif _is_confirmed(event):
        new_status = EventStatus.CONFIRMED
    elif event.assignments.filter(status=AssignmentStatus.PROPOSED).exists():
        new_status = EventStatus.PROPOSED
    else:
        new_status = EventStatus.UNSTAFFED

    if new_status != event.status:
        event.status = new_status
        event.save(update_fields=['status'])
    return new_status


def _is_confirmed(event):
    if event.staffed_count < event.required_animators:
        return False
    required_skill_ids = set(event.required_skills.values_list('id', flat=True))
    if not required_skill_ids:
        return True
    covered_skill_ids = set()
    for a in event.assignments.filter(status=AssignmentStatus.ACCEPTED).select_related('team', 'animator'):
        if a.team:
            covered_skill_ids |= set(a.team.skills.values_list('id', flat=True))
        if a.animator and hasattr(a.animator, 'animator'):
            covered_skill_ids |= set(a.animator.animator.skills.values_list('id', flat=True))
    return required_skill_ids.issubset(covered_skill_ids)


def expire_stale_proposals():
    """R2 — wywoływane z cron co 5-15 min (patrz cron/crontab)."""
    now = timezone.now()
    stale = Assignment.objects.filter(status=AssignmentStatus.PROPOSED, respond_by__lt=now)
    count = 0
    for assignment in stale:
        assignment.status = AssignmentStatus.EXPIRED
        assignment.save(update_fields=['status'])
        recompute_status(assignment.event)
        count += 1
    return count


def recompute_all_active_statuses():
    """Nocny/cykliczny job spójności — łapie przejścia zależne wyłącznie od
    upływu czasu (np. CONFIRMED -> IN_PROGRESS -> DONE), które inaczej
    czekałyby na następną akcję użytkownika."""
    active = Event.objects.exclude(status__in=[EventStatus.SETTLED, EventStatus.CANCELLED])
    for event in active:
        recompute_status(event)
