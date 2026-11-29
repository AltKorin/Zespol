from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from apps.ops.decorators import staff_required

from . import services
from .models import Invoice, InvoiceStatus, Payout


@staff_required
def invoice_list(request):
    period = request.GET.get('period', '')
    status_filter = request.GET.get('status', '')
    invoices = Invoice.objects.select_related('organizer').prefetch_related('events')
    if period:
        year, month = map(int, period.split('-'))
        invoices = invoices.filter(events__start__year=year, events__start__month=month).distinct()
    if status_filter:
        invoices = invoices.filter(status=status_filter)

    to_invoice = Invoice.objects.filter(status__in=[InvoiceStatus.WAITING_REPORT, InvoiceStatus.TO_ISSUE])
    overdue = [i for i in Invoice.objects.filter(status=InvoiceStatus.ISSUED) if i.overdue_days > 0]
    payouts_to_approve = Payout.objects.filter(status='to_approve')
    month_start = timezone.localdate().replace(day=1)
    revenue_month = sum(i.amount_net for i in Invoice.objects.filter(status=InvoiceStatus.PAID, paid_at__gte=month_start))

    return render(request, 'billing/invoices.html', {
        'invoices': invoices,
        'kpi': {
            'to_invoice_amount': sum(i.amount_net for i in to_invoice),
            'overdue_count': len(overdue),
            'overdue_amount': sum(i.amount_net for i in overdue),
            'payouts_to_approve': payouts_to_approve.count(),
            'revenue_month': revenue_month,
        },
    })


@staff_required
def payout_list(request):
    payouts = Payout.objects.select_related('team', 'animator').prefetch_related('lines')
    return render(request, 'billing/payouts.html', {'payouts': payouts})


@staff_required
def issue_invoice(request, pk):
    if request.method != 'POST':
        return HttpResponseBadRequest()
    invoice = get_object_or_404(Invoice, pk=pk)
    invoice.status = InvoiceStatus.ISSUED
    invoice.issue_date = timezone.localdate()
    if not invoice.number:
        invoice.number = f'FV/{invoice.issue_date:%Y}/{invoice.pk:03d}'
    if not invoice.due_date:
        invoice.due_date = invoice.issue_date + timezone.timedelta(days=14)
    invoice.save()
    return render(request, 'billing/_invoice_row.html', {'invoice': invoice})


@staff_required
def remind_invoice(request, pk):
    if request.method != 'POST':
        return HttpResponseBadRequest()
    invoice = get_object_or_404(Invoice, pk=pk)
    services.send_invoice_reminder(invoice)
    return render(request, 'billing/_invoice_row.html', {'invoice': invoice})


@staff_required
def approve_payout(request, pk):
    if request.method != 'POST':
        return HttpResponseBadRequest()
    payout = get_object_or_404(Payout, pk=pk)
    payout.status = 'approved'
    payout.approved_by = request.user
    payout.save(update_fields=['status', 'approved_by'])
    return render(request, 'billing/_payout_row.html', {'payout': payout})
