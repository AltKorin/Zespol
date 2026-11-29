from django.core.management.base import BaseCommand

from apps.comms.services import send_reminders


class Command(BaseCommand):
    help = 'R3 — drabinka przypomnień (T-48h/T-24h/T-6h/T-4h). Idempotentne, bezpieczne co 15 min.'

    def handle(self, *args, **options):
        count = send_reminders()
        self.stdout.write(f'Wysłano {count} powiadomień.')
