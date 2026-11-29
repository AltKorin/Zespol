from django.conf import settings
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords


class InvoiceStatus(models.TextChoices):
    WAITING_REPORT = 'waiting_report', 'Czeka na raport'
    TO_ISSUE = 'to_issue', 'Do wystawienia'
    ISSUED = 'issued', 'Wysłana'
    PAID = 'paid', 'Zapłacona'
    CANCELLED = 'cancelled', 'Anulowana'
    # "Po terminie" jest wyliczane: status=ISSUED and due_date < today (patrz overdue_days)


class Invoice(models.Model):
    number = models.CharField('numer', max_length=20, blank=True, unique=True, null=True)  # FV/2026/141
    organizer = models.ForeignKey('organizers.Organizer', on_delete=models.PROTECT, related_name='invoices')
    events = models.ManyToManyField('events.Event', related_name='invoices')
    amount_net = models.DecimalField('kwota netto', max_digits=10, decimal_places=2)
    vat_rate = models.PositiveSmallIntegerField('VAT %', default=23)
    issue_date = models.DateField('data wystawienia', null=True, blank=True)
    due_date = models.DateField('termin płatności', null=True, blank=True)
    status = models.CharField(max_length=16, choices=InvoiceStatus.choices, default=InvoiceStatus.WAITING_REPORT)
    paid_at = models.DateField(null=True, blank=True)
    reminders_sent = models.PositiveSmallIntegerField(default=0)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'faktura'
        verbose_name_plural = 'faktury'
        ordering = ['-issue_date', '-pk']

    def __str__(self):
        return self.number or f'(bez numeru) — {self.organizer}'

    @property
    def amount_gross(self):
        from decimal import Decimal
        return round(self.amount_net * (1 + Decimal(self.vat_rate) / 100), 2)

    @property
    def overdue_days(self):
        if self.status != InvoiceStatus.ISSUED or not self.due_date or self.due_date >= timezone.localdate():
            return 0
        return (timezone.localdate() - self.due_date).days


class PayoutStatus(models.TextChoices):
    TO_APPROVE = 'to_approve', 'Do zatwierdzenia'
    APPROVED = 'approved', 'Zatwierdzona'
    PAID = 'paid', 'Wypłacona'


class Payout(models.Model):
    period_month = models.DateField('miesiąc')  # pierwszy dzień miesiąca
    team = models.ForeignKey('teams.Team', null=True, blank=True, on_delete=models.SET_NULL, related_name='payouts')
    animator = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='payouts',
    )
    amount = models.DecimalField('kwota', max_digits=9, decimal_places=2)
    status = models.CharField(max_length=12, choices=PayoutStatus.choices, default=PayoutStatus.TO_APPROVE)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='approved_payouts',
    )
    paid_at = models.DateField(null=True, blank=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'wypłata'
        verbose_name_plural = 'wypłaty'
        ordering = ['-period_month']

    def __str__(self):
        who = self.animator or self.team
        return f'{who} — {self.period_month:%Y-%m}'


class PayoutLine(models.Model):
    payout = models.ForeignKey(Payout, on_delete=models.CASCADE, related_name='lines')
    assignment = models.ForeignKey('events.Assignment', on_delete=models.PROTECT, related_name='payout_lines')
    amount = models.DecimalField('kwota', max_digits=8, decimal_places=2)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'pozycja wypłaty'
        verbose_name_plural = 'pozycje wypłat'

    def __str__(self):
        return f'{self.payout} — {self.assignment}'
