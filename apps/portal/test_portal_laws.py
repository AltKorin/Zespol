"""Prawa z docstringu apps/portal/services.py (link do portalu), sprawdzane na losowych zmianach tokenu (Hypothesis)."""
from datetime import timedelta
from unittest import mock

from django.core import signing
from django.test import override_settings
from django.utils import timezone
from hypothesis import given, settings as hsettings, strategies as st
from hypothesis.extra.django import TestCase as HTestCase

from apps.organizers.models import Organizer, OsobaOrganizatora

from .services import SOL, odczytaj_link, utworz_link


class PrawaLinku(HTestCase):
    def setUp(self):
        self.o = OsobaOrganizatora.objects.create(organizer=Organizer.objects.create(name='Hotel Mewa'),
                                                  imie='Ola', email='ola@mewa.pl')

    def test_odczyt_utworzonego(self):
        self.assertEqual(odczytaj_link(utworz_link(self.o)), self.o)

    @hsettings(max_examples=150, deadline=None)
    @given(st.integers(0, 200), st.characters(codec='ascii', exclude_categories=['Cc']))
    def test_zmieniony_token_nigdy_nie_wpuszcza(self, poz, znak):
        t = utworz_link(self.o)
        i = poz % len(t)
        zly = t[:i] + znak + t[i + 1:]
        if zly != t:
            self.assertIsNone(odczytaj_link(zly))

    @given(st.text(max_size=300))
    def test_smieci_to_none_nie_wyjatek(self, t):
        self.assertIsNone(odczytaj_link(t))

    def test_nowy_klucz_usuniecie_i_cudzy_podpis(self):
        t = utworz_link(self.o)
        self.o.uniewaznij()
        self.assertIsNone(odczytaj_link(t))
        t = utworz_link(self.o)
        self.o.delete()
        self.assertIsNone(odczytaj_link(t))
        self.assertIsNone(odczytaj_link(signing.dumps({'o': 1, 'k': 'x'}, salt='inna-sol')))
        self.assertIsNone(odczytaj_link(signing.dumps(['lista'], salt=SOL)))

    @override_settings(PORTAL_LINK_DNI=7)
    def test_przeterminowany(self):
        t = utworz_link(self.o)
        with mock.patch('django.core.signing.time.time', return_value=(timezone.now() + timedelta(days=8)).timestamp()):
            self.assertIsNone(odczytaj_link(t))
