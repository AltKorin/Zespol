"""Instalacja demo: dane przykładowe od nowa (cron co godzinę). Poza DEMO=True nic nie robi — ta sama crontab
dla każdej instalacji, a prawdziwych danych nie da się tym skasować."""
from django.apps import apps
from django.conf import settings
from django.core.management import BaseCommand, call_command


class Command(BaseCommand):
    help = 'Tylko przy DEMO=True: kasuje dane i zasiewa demo od nowa, czyści historię zmian.'

    def handle(self, *args, **opts):
        if not settings.DEMO:
            return
        call_command('seed_demo', flush=True, verbosity=0)
        # simple-history zapisuje każde skasowanie — reset co godzinę zapchałby bazę historią demo
        for model in apps.get_models():
            if model.__name__.startswith('Historical') and hasattr(model, 'history_date'):
                model.objects.all().delete()
        self.stdout.write('demo odświeżone')
