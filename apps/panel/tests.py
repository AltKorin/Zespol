"""Panel koordynatora: dodaj / zmień / usuń dla każdej rzeczy, blokady usuwania, uprawnienia.
Testy negatywne: animator nie wchodzi do panelu, usunięcie z historią nie kasuje danych, `wroc` nie wyprowadza poza serwis."""
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.events.models import Assignment, AssignmentStatus, Equipment, EquipmentBooking, Event, EventStatus
from apps.organizers.models import Organizer, OrganizerStatus
from apps.panel import usuwanie
from apps.teams.models import Skill, Team, TeamMembership


class PanelTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.szef = User.objects.create_user('szef', password='x', role=Role.OWNER)
        cls.anim = User.objects.create_user('anim', password='x', role=Role.ANIMATOR)
        cls.org = Organizer.objects.create(name='Hotel Testowy', type='hotel')
        cls.team = Team.objects.create(name='Delfinki', slug='delfinki', color='#17635F', color_tint='#E0EEED', color_text='#17635F')
        start = timezone.now() + timedelta(days=3)
        cls.event = Event.objects.create(title='Ognisko', kind='bonfire', organizer=cls.org, start=start,
                                         end=start + timedelta(hours=2), required_animators=1)

    def setUp(self):
        self.client.force_login(self.szef)

    # ── dodaj / zmień ────────────────────────────────────────────────────────────────────
    def test_dodaj_organizatora_json_jak_inertia(self):
        r = self.client.post('/organizatorzy/nowy/', {'name': 'Ośrodek Słoneczny', 'type': 'hotel', 'status': 'new',
                             'discount_pct': 0}, content_type='application/json')
        self.assertRedirects(r, '/organizatorzy/', fetch_redirect_response=False)
        self.assertTrue(Organizer.objects.filter(name='Ośrodek Słoneczny').exists())

    def test_pusty_formularz_nie_zapisuje_i_pokazuje_bledy(self):
        r = self.client.post('/organizatorzy/nowy/', {'name': '   '}, content_type='application/json',
                             HTTP_X_INERTIA='true')
        self.assertEqual(r.status_code, 200)
        pola = {p['nazwa']: p for p in r.json()['props']['pola']}
        self.assertTrue(pola['name']['bledy'])
        self.assertEqual(Organizer.objects.count(), 1)

    def test_zespol_dostaje_slug_i_jasny_kolor(self):
        self.client.post('/zespoly/nowy/', {'name': 'Delfinki!', 'color': '#17635f', 'is_active': True},
                         content_type='application/json')
        nowy = Team.objects.exclude(pk=self.team.pk).get()
        self.assertEqual(nowy.slug, 'delfinki-2')
        self.assertEqual(nowy.color, '#17635F')
        self.assertTrue(nowy.color_tint.startswith('#'))

    def test_zly_kolor_odrzucony(self):
        r = self.client.post('/zespoly/nowy/', {'name': 'X', 'color': 'czerwony'}, content_type='application/json',
                             HTTP_X_INERTIA='true')
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Team.objects.filter(name='X').exists())

    def test_osoba_z_zespolem_i_haslem(self):
        r = self.client.post('/osoby/nowy/', {
            'first_name': 'Ola', 'last_name': 'Nowak', 'username': 'ola', 'password': 'Bezpieczne-Haslo-2026',
            'is_active': True, 'teams': [str(self.team.pk)], 'default_fee': '250'}, content_type='application/json')
        self.assertEqual(r.status_code, 302)
        ola = User.objects.get(username='ola')
        self.assertEqual(ola.role, Role.ANIMATOR)
        self.assertTrue(ola.check_password('Bezpieczne-Haslo-2026'))
        self.assertTrue(TeamMembership.objects.filter(animator=ola, team=self.team, left_at__isnull=True).exists())
        # zmiana: wyjście z zespołu zostawia historię członkostwa, puste hasło nie zmienia hasła
        self.client.post(f'/osoby/{ola.pk}/zmien/', {'first_name': 'Ola', 'last_name': 'Nowak', 'username': 'ola',
                         'password': '', 'is_active': True, 'teams': []}, content_type='application/json')
        ola.refresh_from_db()
        self.assertTrue(ola.check_password('Bezpieczne-Haslo-2026'))
        self.assertIsNotNone(TeamMembership.objects.get(animator=ola, team=self.team).left_at)

    def test_nowa_osoba_bez_hasla_odrzucona(self):
        self.client.post('/osoby/nowy/', {'first_name': 'A', 'username': 'bezhasla'}, content_type='application/json')
        self.assertFalse(User.objects.filter(username='bezhasla').exists())

    def test_osoby_nie_pokazuja_superusera(self):
        admin = User.objects.create_superuser('serwis', password='x')
        self.assertEqual(self.client.get(f'/osoby/{admin.pk}/zmien/').status_code, 404)

    def test_wydarzenie_dodaj_z_rodzajem_ze_slownika(self):
        start = (timezone.localtime() + timedelta(days=5)).strftime('%Y-%m-%dT10:00')
        koniec = (timezone.localtime() + timedelta(days=5)).strftime('%Y-%m-%dT12:00')
        r = self.client.post('/wydarzenia/nowe/', {'title': 'Archery', 'kind': 'archery_tag', 'organizer': str(self.org.pk),
                             'start': start, 'end': koniec, 'required_animators': 2}, content_type='application/json')
        self.assertEqual(r.status_code, 302, getattr(r, 'content', b'')[:300])
        self.assertEqual(Event.objects.get(title='Archery').kind_label, 'Archery tag')

    def test_wydarzenie_rodzaj_spoza_slownika_odrzucony(self):
        self.client.post('/wydarzenia/nowe/', {'title': 'Zle', 'kind': 'hakowanie', 'organizer': str(self.org.pk)},
                         content_type='application/json')
        self.assertFalse(Event.objects.filter(title='Zle').exists())

    def test_minione_wydarzenie_bez_alarmu_obsady(self):
        self.assertTrue(self.event.is_unstaffed)
        Event.objects.filter(pk=self.event.pk).update(start=timezone.now() - timedelta(days=2), end=timezone.now() - timedelta(days=2, hours=-2))
        self.event.refresh_from_db()
        self.assertFalse(self.event.is_unstaffed)

    # ── usuń ─────────────────────────────────────────────────────────────────────────────
    def test_usun_pokazuje_skutek_bez_zmian_w_bazie(self):
        r = self.client.get(f'/organizatorzy/{self.org.pk}/usun/')
        self.assertFalse(r.json()['mozna'])
        self.assertEqual(r.json()['zamiast']['akcja'], 'uspij')
        self.assertTrue(Organizer.objects.filter(pk=self.org.pk).exists())

    def test_organizator_z_wydarzeniami_nie_znika_tylko_usypia(self):
        self.client.post(f'/organizatorzy/{self.org.pk}/usun/', {}, content_type='application/json')
        self.assertTrue(Organizer.objects.filter(pk=self.org.pk).exists())
        self.client.post(f'/organizatorzy/{self.org.pk}/usun/', {'zamiast': 'uspij'}, content_type='application/json')
        self.org.refresh_from_db()
        self.assertEqual(self.org.status, OrganizerStatus.DORMANT)

    def test_akcja_zastepcza_innej_rzeczy_odrzucona(self):
        self.client.post(f'/organizatorzy/{self.org.pk}/usun/', {'zamiast': 'wylacz'}, content_type='application/json')
        self.org.refresh_from_db()
        self.assertNotEqual(self.org.status, OrganizerStatus.DORMANT)

    def test_zespol_z_historia_ukryty_bez_historii_usuniety(self):
        Assignment.objects.create(event=self.event, team=self.team, status=AssignmentStatus.PROPOSED,
                                  respond_by=timezone.now() + timedelta(hours=4))
        self.assertFalse(usuwanie.ocen(self.team)['mozna'])
        usuwanie.wykonaj_zamiast(self.team, 'ukryj')
        self.team.refresh_from_db()
        self.assertFalse(self.team.is_active)
        pusty = Team.objects.create(name='Pusty', slug='pusty', color='#000000', color_tint='#EEEEEE', color_text='#000000')
        self.client.post(f'/zespoly/{pusty.pk}/usun/', {}, content_type='application/json')
        self.assertFalse(Team.objects.filter(pk=pusty.pk).exists())

    def test_rozliczone_wydarzenie_nie_do_usuniecia(self):
        Event.objects.filter(pk=self.event.pk).update(status=EventStatus.SETTLED)
        self.event.refresh_from_db()
        with self.assertRaises(usuwanie.Zablokowane):
            usuwanie.usun(self.event)
        self.assertTrue(Event.objects.filter(pk=self.event.pk).exists())

    def test_sprzet_w_uzyciu_zablokowany(self):
        q = Equipment.objects.create(name='Łuki', total_qty=10)
        EquipmentBooking.objects.create(event=self.event, equipment=q, qty=2)
        r = self.client.post(f'/sprzet/{q.pk}/usun/', {}, content_type='application/json')
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Equipment.objects.filter(pk=q.pk).exists())

    def test_umiejetnosc_usunieta_ze_skutkiem(self):
        s = Skill.objects.create(name='Szczudła')
        self.assertIn('Zdejmie', usuwanie.ocen(s)['tekst'])
        self.client.post(f'/umiejetnosci/{s.pk}/usun/', {}, content_type='application/json')
        self.assertFalse(Skill.objects.filter(pk=s.pk).exists())

    # ── uprawnienia i bezpieczeństwo ─────────────────────────────────────────────────────
    def test_animator_nie_wchodzi_do_panelu(self):
        self.client.force_login(self.anim)
        for url in ('/wydarzenia/', '/osoby/', f'/organizatorzy/{self.org.pk}/usun/', '/rozliczenia/faktury/'):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)
        self.client.post(f'/organizatorzy/{self.org.pk}/usun/', {'zamiast': 'uspij'}, content_type='application/json')
        self.org.refresh_from_db()
        self.assertEqual(self.org.status, 'new')

    def test_wroc_nie_wyprowadza_poza_serwis(self):
        r = self.client.post(f'/wydarzenia/{self.event.pk}/zaproponuj/', {'team_id': self.team.pk, 'wroc': 'https://zly.example/'},
                             content_type='application/json')
        self.assertEqual(r['Location'], f'/wydarzenia/{self.event.pk}/')
        r = self.client.post(f'/wydarzenia/{self.event.pk}/zaproponuj/', {'team_id': self.team.pk, 'wroc': '/tablica/'},
                             content_type='application/json')
        self.assertEqual(r['Location'], '/tablica/')

    def test_akcja_get_niedozwolona(self):
        self.assertEqual(self.client.get(f'/wydarzenia/{self.event.pk}/zaproponuj/').status_code, 404)
