"""Prawa z docstringu apps/zapytania/services.py, sprawdzane na setkach losowych wejść (Hypothesis)."""
import json
import uuid
from datetime import timedelta

from django.test import TestCase, override_settings
from django.utils import timezone
from hypothesis import example, given, settings as hsettings, strategies as st
from hypothesis.extra.django import TestCase as HTestCase

from apps.accounts.models import Role, User
from apps.events.models import Event
from apps.organizers.models import Organizer

from .models import StatusZapytania, Zapytanie
from .services import BledneZapytanie, przyjmij, zamien_na_organizatora, zrodlo_nazwa

tekst = st.text(alphabet=st.characters(blacklist_categories=['Cs', 'Cc']), max_size=60)
poprawne = st.fixed_dictionaries({
    'klucz': st.uuids().map(str), 'imie': tekst.filter(lambda s: s.split()), 'email': st.emails(),
    'obiekt': tekst, 'miejscowosc': st.text(max_size=40),
    'uczestnicy': st.one_of(st.none(), st.integers(1, 5000)),
    'termin': st.one_of(st.none(), st.integers(0, 400).map(lambda d: (timezone.localdate() + timedelta(days=d)).isoformat())),
    'atrakcje': st.lists(st.text(min_size=1, max_size=40), max_size=5),
})


class PrawaZapytan(HTestCase):
    @hsettings(max_examples=60, deadline=None)
    @given(poprawne)
    @example({'klucz': 'nul-1', 'imie': 'A\x00na', 'email': 'a@b.pl', 'obiekt': '', 'miejscowosc': '\x00',
              'uczestnicy': None, 'termin': None, 'atrakcje': ['\x00']})  # kontrprzykład: DataError 500
    def test_idempotentne_po_kluczu(self, d):
        try:
            z1, nowe1 = przyjmij(d)
        except BledneZapytanie:
            return  # np. e-mail, który Hypothesis uznaje za poprawny, a Django nie — wtedy nic się nie zapisało
        z2, nowe2 = przyjmij({**d, 'imie': 'Inne imię'})
        self.assertEqual((z1.pk, nowe1, nowe2), (z2.pk, True, False))
        self.assertEqual(Zapytanie.objects.filter(klucz=d['klucz'].strip()).count(), 1)

    @hsettings(max_examples=60, deadline=None)
    @given(st.fixed_dictionaries({'klucz': st.one_of(st.just(''), st.just('   '), st.uuids().map(str)),
                                  'imie': st.one_of(st.just(''), st.just('  '), tekst),
                                  'email': st.one_of(st.just('nie-email'), st.just(''), st.emails()),
                                  'uczestnicy': st.one_of(st.integers(-5, 0), st.integers(5001, 10**6)),
                                  'termin': st.integers(1, 3000).map(lambda d: (timezone.localdate() - timedelta(days=d)).isoformat())}))
    def test_niepoprawne_nigdy_nie_zapisane(self, d):
        # zawsze co najmniej jedno pole złe (uczestnicy spoza zakresu, termin w przeszłości)
        with self.assertRaises(BledneZapytanie):
            przyjmij(d)
        self.assertFalse(Zapytanie.objects.exists())

    @hsettings(max_examples=30, deadline=None)
    @given(st.emails(), st.booleans())
    def test_organizator_bez_duplikatow_po_emailu(self, email, wielkie):
        a = Zapytanie.objects.create(klucz=uuid.uuid4().hex, imie='A', email=email)
        b = Zapytanie.objects.create(klucz=uuid.uuid4().hex, imie='B', email=email.upper() if wielkie else email)
        self.assertEqual(zamien_na_organizatora(a).pk, zamien_na_organizatora(b).pk)
        self.assertEqual(Organizer.objects.filter(email__iexact=email).count(), 1)


@override_settings(ZAPYTANIA_TOKEN='sekret-testowy')
class ApiZapytan(TestCase):
    URL = '/api/zapytania/'

    def wyslij(self, dane, token='sekret-testowy', **kw):
        return self.client.post(self.URL, json.dumps(dane) if not isinstance(dane, str) else dane,
                                content_type='application/json', HTTP_AUTHORIZATION=f'Bearer {token}', **kw)

    def test_przyjmuje_i_drugi_raz_nie_duplikuje(self):
        d = {'klucz': 'abc-1', 'imie': 'Anna', 'email': 'anna@hotel.pl', 'obiekt': 'Hotel Mewa', 'atrakcje': ['Archery tag']}
        r1, r2 = self.wyslij(d), self.wyslij(d)
        self.assertEqual((r1.status_code, r2.status_code), (201, 200))
        self.assertEqual(r1.json()['id'], r2.json()['id'])

    def test_zly_token_brak_tokenu(self):
        self.assertEqual(self.wyslij({'klucz': 'x'}, token='zly').status_code, 401)
        self.assertEqual(self.client.post(self.URL, '{}', content_type='application/json').status_code, 401)
        self.assertFalse(Zapytanie.objects.exists())

    def test_smieci_i_rozmiar(self):
        self.assertEqual(self.wyslij('{to nie json').status_code, 400)
        self.assertEqual(self.wyslij('[1,2]').status_code, 400)
        self.assertEqual(self.wyslij({'klucz': 'k', 'imie': 'A', 'email': 'zly'}).status_code, 400)
        self.assertEqual(self.wyslij({'klucz': 'k', 'imie': 'A', 'email': 'a@b.pl', 'wiadomosc': 'x' * 30000}).status_code, 413)
        self.assertFalse(Zapytanie.objects.exists())

    def test_get_niedozwolony(self):
        self.assertEqual(self.client.get(self.URL).status_code, 405)

    @override_settings(ZAPYTANIA_TOKEN='')
    def test_flaga_wylaczona_endpointu_nie_ma(self):
        self.assertEqual(self.wyslij({'klucz': 'x'}, token='').status_code, 404)


class PrzeplywZapytania(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_user('szef', password='x', role=Role.OWNER))
        self.z, _ = przyjmij({'klucz': 'k1', 'imie': 'Anna Mewa', 'email': 'anna@mewa.pl', 'obiekt': 'Hotel Mewa',
                              'miejscowosc': 'Łeba', 'uczestnicy': 30, 'atrakcje': ['Archery tag'],
                              'termin': (timezone.localdate() + timedelta(days=20)).isoformat()})

    def test_zamiana_na_wydarzenie(self):
        r = self.client.post(f'/zapytania/{self.z.pk}/wydarzenie/')
        self.assertEqual(r['Location'], f'/wydarzenia/nowe/?zapytanie={self.z.pk}')
        strona = self.client.get(r['Location'], HTTP_X_INERTIA='true').json()['props']
        pola = {p['nazwa']: p['wartosc'] for p in strona['pola']}
        self.assertEqual(pola['venue_name'], 'Hotel Mewa')
        self.assertEqual(pola['kids_count'], '30')
        self.z.refresh_from_db()
        d = {**pola, 'kind': 'archery_tag', 'required_animators': 2}
        self.client.post(f'/wydarzenia/nowe/?zapytanie={self.z.pk}', d, content_type='application/json')
        self.z.refresh_from_db()
        self.assertEqual(self.z.status, StatusZapytania.WYDARZENIE)
        self.assertEqual(Event.objects.get().organizer, self.z.organizator)

    def test_odrzuc_i_usun(self):
        self.client.post(f'/zapytania/{self.z.pk}/odrzuc/')
        self.z.refresh_from_db()
        self.assertEqual(self.z.status, StatusZapytania.ODRZUCONE)
        self.client.post(f'/zapytania/{self.z.pk}/usun/', {}, content_type='application/json')
        self.assertFalse(Zapytanie.objects.exists())

    def test_animator_nie_widzi_zapytan(self):
        self.client.force_login(User.objects.create_user('a', password='x', role=Role.ANIMATOR))
        self.assertEqual(self.client.get('/zapytania/').status_code, 403)
        self.assertEqual(self.client.post(f'/zapytania/{self.z.pk}/odrzuc/').status_code, 403)


class NazwaZrodla(TestCase):
    def test_znane_i_nieznane(self):
        self.assertEqual(zrodlo_nazwa('zapytanie-animacje'), 'animacje.sudomie.pl')
        self.assertEqual(zrodlo_nazwa('telefon / mail'), 'telefon / mail')
        self.assertEqual(zrodlo_nazwa('cos-nowego'), 'cos-nowego')
        self.assertEqual(zrodlo_nazwa(''), '')

    def test_lista_pokazuje_nazwe(self):
        self.client.force_login(User.objects.create_user('szef', password='x', role=Role.OWNER))
        przyjmij({'klucz': 'k2', 'zrodlo': 'zapytanie-animacje', 'imie': 'Ola', 'email': 'ola@x.pl'})
        z = self.client.get('/zapytania/', HTTP_X_INERTIA='true').json()['props']['zapytania'][0]
        self.assertEqual(z['zrodlo'], 'animacje.sudomie.pl')
