from django.core.management import call_command
from django.test import Client, TestCase

from apps.accounts.models import Role, User


class SmokeTestCase(TestCase):
    """Jak 108/108 w Agencja Kelnerska Kaszuby: każdy URL panelu zwraca 200
    dla właściciela, LoginEvent faktycznie się zapisuje."""

    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo')
        cls.owner = User.objects.filter(role=Role.OWNER).first() or User.objects.create_user(
            username='owner_test', role=Role.OWNER, password='ownerpass12345',
        )
        cls.owner.set_password('ownerpass12345')
        cls.owner.save()
        cls.animator = User.objects.filter(role=Role.ANIMATOR).first()

    def test_owner_pages_return_200(self):
        client = Client()
        client.force_login(self.owner)
        for path in [
            '/', '/wydarzenia/', '/wydarzenia/?widok=bez_obsady', '/wydarzenia/?widok=minione',
            '/wydarzenia/?widok=odwolane', '/wydarzenia/nowe/', '/kalendarz/', '/kalendarz/?rok=2026&miesiac=13',
            '/tablica/', '/tablica/?dzien=zle', '/osoby/', '/osoby/nowy/', '/zespoly/', '/zespoly/nowy/',
            '/organizatorzy/', '/organizatorzy/?q=hotel', '/umiejetnosci/', '/sprzet/',
            '/rozliczenia/faktury/', '/rozliczenia/wyplaty/', '/zapytania/', '/zapytania/?widok=zamkniete',
            '/kalendarz/?rok=9999&miesiac=12', '/kalendarz/?rok=x', '/kalendarz/?widok=tydzien',
            '/kalendarz/?widok=tydzien&od=2026-11-30', '/kalendarz/?widok=tydzien&od=zle', '/kalendarz/?widok=tydzien&od=2026-02-30',
            '/kalendarz/?widok=tydzien&od=9999-12-31', '/kalendarz/?widok=tydzien&od=0001-01-01', '/kalendarz/?widok=tydzien&od=',
        ]:
            with self.subTest(path=path):
                response = client.get(path)
                self.assertEqual(response.status_code, 200, f'{path} -> {response.status_code}')

    def test_login_records_login_event(self):
        from apps.accounts.models import LoginEvent

        client = Client()
        client.login(username=self.owner.username, password='ownerpass12345')
        self.assertTrue(LoginEvent.objects.filter(user=self.owner, event_type=LoginEvent.LOGIN).exists())

    def test_animator_redirected_from_owner_dashboard_to_mobile(self):
        client = Client()
        client.force_login(self.animator)
        response = client.get('/', follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('/moje/', response.redirect_chain[-1][0])

    def test_animator_cannot_access_staff_only_board(self):
        client = Client()
        client.force_login(self.animator)
        response = client.get('/tablica/')
        self.assertEqual(response.status_code, 403)

    def test_every_event_page_and_edit_form_return_200(self):
        from apps.events.models import Event
        client = Client()
        client.force_login(self.owner)
        for e in Event.objects.all()[:10]:
            for path in (f'/wydarzenia/{e.pk}/', f'/wydarzenia/{e.pk}/zmien/', f'/wydarzenia/{e.pk}/usun/'):
                with self.subTest(path=path):
                    self.assertEqual(client.get(path).status_code, 200)

    def test_mobile_pages_return_200_for_animator(self):
        client = Client()
        client.force_login(self.animator)
        for path in ['/moje/', '/moje/zespol/', '/moje/dostepnosc/', '/moje/dostepnosc/nowa/']:
            with self.subTest(path=path):
                response = client.get(path)
                self.assertEqual(response.status_code, 200, f'{path} -> {response.status_code}')
