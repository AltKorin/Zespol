from django.core.management.base import BaseCommand

from apps.billing.services import ensure_invoice_for_event
from apps.events.models import Event, EventStatus
from apps.events.services import recompute_all_active_statuses


class Command(BaseCommand):
    help = 'R1 — job spójności: łapie przejścia statusu zależne wyłącznie od upływu czasu (np. DONE) i odpala fakturowanie (R5).'

    def handle(self, *args, **options):
        recompute_all_active_statuses()
        created = 0
        for event in Event.objects.filter(status=EventStatus.DONE):
            if ensure_invoice_for_event(event):
                created += 1
        self.stdout.write(f'Statusy przeliczone. Utworzono {created} nowych faktur (WAITING_REPORT).')
