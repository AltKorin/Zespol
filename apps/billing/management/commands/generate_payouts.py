from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.billing.services import generate_monthly_payouts


class Command(BaseCommand):
    help = 'R7 — domyka wypłaty za miesiąc poprzedni w stanie to_approve. Uruchamiane 1. dnia miesiąca.'

    def handle(self, *args, **options):
        today = timezone.localdate()
        prev_month_last_day = today.replace(day=1) - timezone.timedelta(days=1)
        count = generate_monthly_payouts(prev_month_last_day)
        self.stdout.write(f'Utworzono {count} pozycji wypłat za {prev_month_last_day:%Y-%m}.')
