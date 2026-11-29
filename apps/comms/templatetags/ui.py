"""Jedno miejsce mapowania status -> klasa CSS pilla (patrz DJANGO_PLAN.md sekcja 5:
„Nigdy nie wpisuj hexów w szablonach ad hoc")."""
from django import template

register = template.Library()

STATUS_STYLES = {
    # Event
    'draft': 'neutral', 'unstaffed': 'alarm', 'proposed': 'warn', 'confirmed': 'ok',
    'in_progress': 'info', 'done': 'neutral', 'settled': 'ok', 'cancelled': 'neutral',
    # Assignment
    'accepted': 'ok', 'declined': 'neutral', 'expired': 'alarm',
    # Invoice
    'waiting_report': 'warn', 'to_issue': 'warn', 'issued': 'info', 'paid': 'ok',
    # Payout
    'to_approve': 'warn', 'approved': 'info',
    # Organizer
    'new': 'warn', 'active': 'ok', 'key': 'info', 'dormant': 'neutral',
}


@register.filter
def status_class(value):
    return STATUS_STYLES.get(value, 'neutral')


@register.filter
def team_slug_class(team):
    return f'team-{team.slug}' if team else ''
