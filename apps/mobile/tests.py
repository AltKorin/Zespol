"""Telefon: osoba widzi i zmienia tylko swoje zlecenia; dane z formularzy są walidowane (bez 500)."""
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import LoginEvent, Role, User
from apps.events.models import Assignment, AssignmentStatus, CheckIn, Event, EventReport
from apps.organizers.models import Organizer
from apps.teams.models import Availability, Team, TeamMembership


class TelefonTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ja = User.objects.create_user('ja', password='haslo-ja-2026', role=Role.ANIMATOR)
        cls.obcy = User.objects.create_user('obcy', password='x', role=Role.ANIMATOR)
        org = Organizer.objects.create(name='Hotel')
        cls.team = Team.objects.create(name='Iskierki', slug='iskierki', color='#E2603A', color_tint='#FDEEE9', color_text='#E2603A')
        TeamMembership.objects.create(team=cls.team, animator=cls.ja, joined_at=timezone.localdate())
        s = timezone.now() + timedelta(days=2)
        cls.e = Event.objects.create(title='Urodziny', organizer=org, start=s, end=s + timedelta(hours=2), required_animators=1)
        cls.moje = Assignment.objects.create(event=cls.e, animator=cls.ja, status=AssignmentStatus.PROPOSED, respond_by=s - timedelta(hours=4))
        cls.cudze = Assignment.objects.create(event=cls.e, animator=cls.obcy, status=AssignmentStatus.PROPOSED, respond_by=s - timedelta(hours=4))
        cls.zespolowe = Assignment.objects.create(event=cls.e, team=cls.team, status=AssignmentStatus.PROPOSED, respond_by=s - timedelta(hours=4), is_support=True)

    def setUp(self):
        self.client.force_login(self.ja)

    def test_strony_telefonu(self):
        for url in ('/moje/', '/moje/?tab=tydzien', '/moje/?tab=historia', '/moje/?tab=cokolwiek', '/moje/zespol/',
                    '/moje/dostepnosc/', '/moje/dostepnosc/nowa/', f'/moje/zlecenia/{self.moje.pk}/', f'/moje/zlecenia/{self.zespolowe.pk}/'):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_cudze_zlecenie_niewidoczne_i_nie_do_przyjecia(self):
        self.assertEqual(self.client.get(f'/moje/zlecenia/{self.cudze.pk}/').status_code, 404)
        self.assertEqual(self.client.post(f'/moje/zlecenia/{self.cudze.pk}/biore/').status_code, 404)
        self.assertEqual(self.client.post(f'/moje/zlecenia/{self.cudze.pk}/jestem/').status_code, 404)
        self.cudze.refresh_from_db()
        self.assertEqual(self.cudze.status, AssignmentStatus.PROPOSED)

    def test_biore_i_druga_odpowiedz_bez_zmian(self):
        self.client.post(f'/moje/zlecenia/{self.moje.pk}/biore/')
        self.moje.refresh_from_db()
        self.assertEqual(self.moje.status, AssignmentStatus.ACCEPTED)
        self.client.post(f'/moje/zlecenia/{self.moje.pk}/nie-moge/')
        self.moje.refresh_from_db()
        self.assertEqual(self.moje.status, AssignmentStatus.ACCEPTED)

    def test_get_nie_zmienia_zlecenia(self):
        self.client.get(f'/moje/zlecenia/{self.moje.pk}/biore/')
        self.moje.refresh_from_db()
        self.assertEqual(self.moje.status, AssignmentStatus.PROPOSED)

    def test_meldunek_idempotentny_i_odporny_na_smieci(self):
        Assignment.objects.filter(pk=self.moje.pk).update(status=AssignmentStatus.ACCEPTED)
        for dane in ({'lat': 'abc', 'lng': '999'}, {'lat': 54.1, 'lng': 18.2}):
            self.client.post(f'/moje/zlecenia/{self.moje.pk}/jestem/', dane, content_type='application/json')
        c = CheckIn.objects.get(assignment=self.moje)
        self.assertIsNone(c.lat)
        self.assertIsNone(c.lng)

    def test_raport_dopiero_po_wydarzeniu_i_nastroj_1_do_5(self):
        Assignment.objects.filter(pk=self.moje.pk).update(status=AssignmentStatus.ACCEPTED)
        r = self.client.post(f'/moje/zlecenia/{self.moje.pk}/raport/', {'went_well': 'ok'}, content_type='application/json')
        self.assertEqual(r.status_code, 302)
        self.assertFalse(EventReport.objects.filter(event=self.e, submitted_at__isnull=False).exists())
        Event.objects.filter(pk=self.e.pk).update(start=timezone.now() - timedelta(hours=3), end=timezone.now() - timedelta(hours=1))
        self.client.post(f'/moje/zlecenia/{self.moje.pk}/raport/', {'client_mood': '9', 'extra_hours': '-2'}, content_type='application/json')
        self.assertFalse(EventReport.objects.filter(event=self.e, submitted_at__isnull=False).exists())
        self.client.post(f'/moje/zlecenia/{self.moje.pk}/raport/', {'client_mood': '5', 'extra_hours': '0', 'went_well': 'super'},
                         content_type='application/json')
        self.assertEqual(EventReport.objects.get(event=self.e).client_mood, 5)

    def test_dostepnosc_dodaj_zmien_usun_i_walidacja(self):
        s = (timezone.localtime() + timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        k = (timezone.localtime() + timedelta(days=1, hours=3)).strftime('%Y-%m-%dT%H:%M')
        self.client.post('/moje/dostepnosc/nowa/', {'start': k, 'end': s, 'kind': 'off'}, content_type='application/json')
        self.assertFalse(Availability.objects.exists())  # koniec przed początkiem
        self.client.post('/moje/dostepnosc/nowa/', {'start': 'jutro', 'end': '', 'kind': 'off'}, content_type='application/json')
        self.assertFalse(Availability.objects.exists())  # śmieci zamiast daty — błąd w formularzu, nie 500
        self.client.post('/moje/dostepnosc/nowa/', {'start': s, 'end': k, 'kind': 'off', 'reason': 'urlop'}, content_type='application/json')
        w = Availability.objects.get(animator=self.ja)
        self.client.post(f'/moje/dostepnosc/{w.pk}/zmien/', {'start': s, 'end': k, 'kind': 'partial', 'reason': 'rano'}, content_type='application/json')
        w.refresh_from_db()
        self.assertEqual(w.kind, 'partial')
        self.client.post(f'/moje/dostepnosc/{w.pk}/usun/')
        self.assertFalse(Availability.objects.exists())

    def test_cudza_dostepnosc_niedostepna(self):
        w = Availability.objects.create(animator=self.obcy, start=timezone.now(), end=timezone.now() + timedelta(hours=1))
        self.assertEqual(self.client.get(f'/moje/dostepnosc/{w.pk}/zmien/').status_code, 404)
        self.assertEqual(self.client.post(f'/moje/dostepnosc/{w.pk}/usun/').status_code, 404)
        self.assertTrue(Availability.objects.filter(pk=w.pk).exists())


class LogowanieTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.u = User.objects.create_user('ola', password='haslo-ola-2026', role=Role.ANIMATOR)

    def test_logowanie_json_i_bezpieczny_next(self):
        r = self.client.post('/logowanie/?next=https://zly.example/', {'login': 'ola', 'haslo': 'haslo-ola-2026'}, content_type='application/json')
        self.assertEqual(r['Location'], '/')
        self.assertTrue(LoginEvent.objects.filter(user=self.u, event_type=LoginEvent.LOGIN).exists())

    def test_zle_haslo_zapisane_jako_nieudane(self):
        r = self.client.post('/logowanie/', {'login': 'ola', 'haslo': 'zle'}, content_type='application/json', HTTP_X_INERTIA='true')
        self.assertEqual(r.json()['props']['blad'], 'Zły login albo hasło.')
        self.assertTrue(LoginEvent.objects.filter(event_type=LoginEvent.FAILED, username_attempted='ola').exists())
