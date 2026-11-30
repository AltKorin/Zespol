"""Prawa słownika branży (config/branza.py):
- każda branża w data/branze.json jest kompletna i ma unikalne id rodzajów (≤ 20 znaków, pole Event.kind),
- rodzaj_nazwa(x) nigdy nie rzuca i zawsze zwraca napis (rodzaj spoza słownika = samo id),
- nieznana BRANZA daje czytelny błąd, nie KeyError w środku widoku."""
from django.test import SimpleTestCase, TestCase, override_settings
from hypothesis import given, strategies as st

from config import branza


class SlownikBranzyTests(SimpleTestCase):
    def test_kazda_branza_kompletna(self):
        for nazwa, dane in branza.wszystkie().items():
            with self.subTest(nazwa):
                branza.sprawdz(nazwa, dane)

    def test_niekompletny_wpis_odrzucony(self):
        with self.assertRaisesMessage(ValueError, 'brak pól'):
            branza.sprawdz('x', {'marka': 'X'})

    def test_powtorzone_puste_i_za_dlugie_id_odrzucone(self):
        baza = {k: '' for k in branza.WYMAGANE}
        for rodzaje in ([{'id': 'a'}, {'id': 'a'}], [{'id': ''}], [{'id': 'x' * 21}], []):
            with self.subTest(rodzaje=rodzaje), self.assertRaises(ValueError):
                branza.sprawdz('x', {**baza, 'rodzaje': rodzaje})

    @override_settings(BRANZA='nie-ma-takiej')
    def test_nieznana_branza_czytelny_blad(self):
        with self.assertRaisesMessage(ValueError, 'nieznana branża'):
            branza.biezaca()

    def test_znany_rodzaj_ma_nazwe(self):
        self.assertEqual(branza.rodzaj_nazwa('archery_tag'), 'Archery tag')

    @given(st.text(max_size=40))
    def test_rodzaj_nazwa_nigdy_nie_rzuca(self, kind):
        self.assertIsInstance(branza.rodzaj_nazwa(kind), str)


class StartNowejInstalacji(TestCase):
    """Nowa instalacja (produkcja bez seed_demo): umiejętności ze słownika branży są od razu, puste listy prowadzą do „dodaj”."""

    def test_umiejetnosci_ze_slownika_po_migracji(self):
        from apps.teams.models import Skill
        from config.branza import biezaca
        self.assertTrue(set(biezaca()['umiejetnosci']) <= set(Skill.objects.values_list('name', flat=True)))

    def test_pusta_lista_ma_link_dodaj(self):
        from apps.accounts.models import Role, User
        from apps.teams.models import Team
        Team.objects.all().delete()
        self.client.force_login(User.objects.create_user('szef', password='x', role=Role.OWNER))
        pola = {p['nazwa']: p for p in self.client.get('/osoby/nowy/', HTTP_X_INERTIA='true').json()['props']['pola']}
        self.assertEqual(pola['teams']['dodaj'], {'url': '/zespoly/nowy/', 'etykieta': 'Dodaj zespół'})
        self.assertIsNone(pola['skills']['dodaj'])  # umiejętności są (migracja), więc bez linku
        self.assertIsNone(pola['role']['dodaj'])     # zwykły wybór (nie z bazy) nigdy nie dostaje linku
