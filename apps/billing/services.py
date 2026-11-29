"""R5-R7 (patrz design_handoff/DJANGO_PLAN.md, sekcja 3)."""
from datetime import datetime, timedelta

from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone

from .models import Invoice, InvoiceStatus, Payout, PayoutLine


def ensure_invoice_for_event(event):
    """R5 — faktura powstaje w WAITING_REPORT, gdy wydarzenie jest DONE."""
    if event.invoices.exists():
        return None
    invoice = Invoice.objects.create(
        organizer=event.organizer, amount_net=event.price_net or 0, status=InvoiceStatus.WAITING_REPORT,
    )
    invoice.events.add(event)
    return invoice


def mark_report_submitted_effects(event):
    """R5 — raport blokuje fakturę: odblokowanie tylko gdy raport RZECZYWIŚCIE
    złożony. Sprawdzane tutaj, nie tylko w wywołującym — to jest sedno reguły,
    nie szczegół implementacyjny widoku."""
    report = getattr(event, 'report', None)
    if not report or not report.submitted_at:
        return
    event.invoices.filter(status=InvoiceStatus.WAITING_REPORT).update(status=InvoiceStatus.TO_ISSUE)


def send_invoice_reminder(invoice):
    """R6 — akcja „Przypomnij” z widoku Rozliczeń. Zwraca False (i nic nie liczy), gdy organizator nie ma e-maila.
    Nadawca no-reply@sudomie.pl, odpowiedź klienta trafia do koordynatora (Reply-To: KONTAKT_EMAIL)."""
    if not invoice.organizer.email:
        return False
    EmailMessage(
        subject=f'Przypomnienie o płatności — faktura {invoice.number or invoice.pk}',
        body=(f'Dzień dobry,\n\nprzypominamy o płatności za fakturę {invoice.number or invoice.pk} '
              f'na kwotę {invoice.amount_net} zł netto — termin minął {invoice.overdue_days} dni temu.\n\n'
              f'Jeśli płatność już wyszła, prosimy zignorować tę wiadomość.\n\n{settings.BRAND}'),
        to=[invoice.organizer.email], reply_to=[settings.KONTAKT_EMAIL] if settings.KONTAKT_EMAIL else None,
    ).send()
    invoice.reminders_sent += 1
    invoice.save(update_fields=['reminders_sent'])
    return True


def generate_monthly_payouts(period_month):
    """R7 — domykane 1. dnia miesiąca w stanie `to_approve` dla miesiąca poprzedniego.
    Idempotentne: przydział z już istniejącą `PayoutLine` jest pomijany."""
    from apps.events.models import Assignment, AssignmentStatus

    month_start = period_month.replace(day=1)
    next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
    range_start = timezone.make_aware(datetime.combine(month_start, datetime.min.time()))
    range_end = timezone.make_aware(datetime.combine(next_month, datetime.min.time()))

    assignments = Assignment.objects.filter(
        status=AssignmentStatus.ACCEPTED, start__gte=range_start, start__lt=range_end,
        payout_lines__isnull=True,
    ).select_related('animator__animator', 'team')

    payouts_by_key = {}
    created = 0
    for a in assignments:
        is_individual = a.animator_id is not None
        key = ('animator', a.animator_id) if is_individual else ('team', a.team_id)
        payout = payouts_by_key.get(key)
        if payout is None:
            payout, _ = Payout.objects.get_or_create(
                period_month=month_start,
                animator=a.animator if is_individual else None,
                team=None if is_individual else a.team,
                defaults={'amount': 0},
            )
            payouts_by_key[key] = payout

        if a.fee is not None:
            amount = a.fee
        elif is_individual and hasattr(a.animator, 'animator'):
            amount = a.animator.animator.default_fee
        else:
            amount = 0

        PayoutLine.objects.create(payout=payout, assignment=a, amount=amount)
        payout.amount = (payout.amount or 0) + amount
        payout.save(update_fields=['amount'])
        created += 1

    return created
