"""Prawa słownika branży (config/branza.py):
- każda branża w data/branze.json jest kompletna i ma unikalne id rodzajów (≤ 20 znaków, pole Event.kind),
- rodzaj_nazwa(x) nigdy nie rzuca i zawsze zwraca napis (rodzaj spoza słownika = samo id),
- nieznana BRANZA daje czytelny błąd, nie KeyError w środku widoku."""
from django.test import SimpleTestCase, override_settings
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
