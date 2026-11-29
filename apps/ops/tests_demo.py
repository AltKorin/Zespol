"""Instalacja demo: reset i wejście jednym kliknięciem działają TYLKO przy DEMO=True."""
from django.core.management import call_command
from django.test import TestCase, override_settings

from apps.accounts.models import Role, User
from apps.events.models import Event
from apps.organizers.models import Organizer


class DemoTestCase(TestCase):
    @override_settings(DEMO=False)
    def test_poza_demo_reset_niczego_nie_rusza(self):
        Organizer.objects.create(name='Prawdziwy klient')
        User.objects.create_user('prawdziwy', role=Role.COORDINATOR)
        call_command('odswiez_demo')
        self.assertTrue(Organizer.objects.filter(name='Prawdziwy klient').exists())
        self.assertTrue(User.objects.filter(username='prawdziwy').exists())

    @override_settings(DEMO=False)
    def test_poza_demo_brak_wejscia_jednym_kliknieciem(self):
        call_command('seed_demo', verbosity=0)
        self.assertEqual(self.client.post('/demo/koordynator/').status_code, 404)
        self.assertNotIn('_auth_user_id', self.client.session)

    @override_settings(DEMO=True)
    def test_demo_reset_i_wejscie(self):
        call_command('odswiez_demo')
        ile = Event.objects.count()
        Organizer.objects.create(name='Wpis odwiedzającego')
        call_command('odswiez_demo')
        self.assertFalse(Organizer.objects.filter(name='Wpis odwiedzającego').exists())
        self.assertEqual(Event.objects.count(), ile)
        self.assertEqual(Organizer.history.count(), 0)  # historia demo wyczyszczona
        self.assertEqual(self.client.get('/demo/koordynator/').status_code, 404)  # tylko POST
        self.assertEqual(self.client.post('/demo/szef/').status_code, 404)  # tylko znane konta
        r = self.client.post('/demo/animator/')
        self.assertEqual(r['Location'], '/moje/')
        self.assertEqual(self.client.get('/zapytania/').status_code, 403)  # animator demo nie wchodzi do panelu
