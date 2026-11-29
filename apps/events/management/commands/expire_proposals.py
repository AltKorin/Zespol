from django.core.management.base import BaseCommand

from apps.events.services import expire_stale_proposals


class Command(BaseCommand):
    help = 'R2 — wygasza przydziały PROPOSED, którym minął termin odpowiedzi.'

    def handle(self, *args, **options):
        count = expire_stale_proposals()
        self.stdout.write(f'Wygaszono {count} przydziałów.')
