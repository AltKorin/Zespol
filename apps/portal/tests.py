"""Portal organizatora: osoba hotelu widzi tylko swoje; dostęp odcina usunięcie; flaga wyłącza całość."""
from datetime import timedelta

from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.comms.models import Message, MessageAudience
from apps.events.models import Event
from apps.organizers.models import Organizer, OsobaOrganizatora
from apps.zapytania.models import Zapytanie

from .services import utworz_link

I = {'HTTP_X_INERTIA': 'true'}


@override_settings(PORTAL_ORGANIZATORA=True, KONTAKT_EMAIL='biuro@x.pl')
class PortalTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.mewa = Organizer.objects.create(name='Hotel Mewa', city='Łeba', type='hotel')
        cls.obcy = Organizer.objects.create(name='Hotel Obcy', type='hotel')
        s = timezone.now() + timedelta(days=5)
        cls.e = Event.objects.create(title='Animacje w Mewie', organizer=cls.mewa, start=s, end=s + timedelta(hours=3), required_animators=2)
        cls.cudze = Event.objects.create(title='Cudze', organizer=cls.obcy, start=s, end=s + timedelta(hours=2), required_animators=1)
        Message.objects.create(event=cls.e, body='wewnętrzna notatka', audience=MessageAudience.INTERNAL)
        Message.objects.create(event=cls.e, body='dla hotelu', audience=MessageAudience.ALL)
        cls.ola = OsobaOrganizatora.objects.create(organizer=cls.mewa, imie='Ola Recepcja', email='Ola@Mewa.pl')

    def wejdz(self, osoba=None):
        r = self.client.post(f'/portal/wejdz/{utworz_link(osoba or self.ola)}/')
        self.assertEqual(r['Location'], '/portal/')

    def test_bez_sesji_na_logowanie(self):
        for url in ('/portal/', f'/portal/wydarzenia/{self.e.pk}/', '/portal/zamow/'):
            self.assertEqual(self.client.get(url)['Location'], '/portal/logowanie/')

    def test_get_linku_nie_loguje(self):  # skaner linków w poczcie otwiera GET
        r = self.client.get(f'/portal/wejdz/{utworz_link(self.ola)}/', **I).json()
        self.assertEqual(r['props']['osoba']['obiekt'], 'Hotel Mewa')
        self.assertEqual(self.client.get('/portal/')['Location'], '/portal/logowanie/')
        self.assertIsNone(self.client.get('/portal/wejdz/zly-token/', **I).json()['props']['osoba'])
        self.assertEqual(self.client.post('/portal/wejdz/zly-token/').status_code, 200)

    def test_sezon_tylko_swoje_i_bez_wewnetrznych(self):
        self.wejdz()
        p = self.client.get('/portal/', **I).json()['props']
        self.assertEqual([w['tytul'] for w in p['nadchodzace']], ['Animacje w Mewie'])
        self.assertEqual(p['nadchodzace'][0]['status'], 'W przygotowaniu')  # nie „bez obsady”
        self.assertEqual(self.client.get(f'/portal/wydarzenia/{self.cudze.pk}/').status_code, 404)
        self.assertEqual(self.client.post(f'/portal/wydarzenia/{self.cudze.pk}/', {'tresc': 'x'}).status_code, 404)
        w = self.client.get(f'/portal/wydarzenia/{self.e.pk}/', **I).json()['props']['wiadomosci']
        self.assertEqual([m['tresc'] for m in w], ['dla hotelu'])

    def test_odpowiedz_hotelu_i_mail_do_koordynatora(self):
        self.wejdz()
        self.client.post(f'/portal/wydarzenia/{self.e.pk}/', {'tresc': '  Sala od 9:30  '})
        m = Message.objects.get(portal_author=self.ola)
        self.assertEqual((m.body, m.audience, m.kto), ('Sala od 9:30', MessageAudience.ALL, 'Ola Recepcja (Hotel Mewa)'))
        self.assertEqual(mail.outbox[-1].to, ['biuro@x.pl'])
        self.client.post(f'/portal/wydarzenia/{self.e.pk}/', {'tresc': '   '})
        self.assertEqual(Message.objects.filter(portal_author=self.ola).count(), 1)

    def test_usuniecie_i_nowy_klucz_odcinaja_sesje(self):
        self.wejdz()
        self.assertEqual(self.client.get('/portal/').status_code, 200)
        self.ola.uniewaznij()
        self.assertEqual(self.client.get('/portal/')['Location'], '/portal/logowanie/')
        druga = OsobaOrganizatora.objects.create(organizer=self.mewa, imie='Kierownik', email='k@mewa.pl')
        self.wejdz(druga)
        druga.delete()
        self.assertEqual(self.client.get('/portal/')['Location'], '/portal/logowanie/')

    def test_prosba_o_link_nie_zdradza_adresow_i_ma_limit(self):
        for email in ('nikt@nigdzie.pl', 'ola@mewa.pl', 'OLA@MEWA.PL'):
            r = self.client.post('/portal/logowanie/', {'email': email}, **I).json()
            self.assertTrue(r['props']['wyslano'])
        self.assertEqual(len(mail.outbox), 1)  # nieznany adres: nic; drugi raz w 2 min: nic
        self.assertIn('/portal/wejdz/', mail.outbox[0].body)
        self.client.post('/portal/logowanie/', {'email': 'ola@mewa.pl', 'strona': 'http://spam'})
        self.assertEqual(len(mail.outbox), 1)

    def test_zamow_termin_trafia_do_zapytan_klienta(self):
        self.wejdz()
        dzis = timezone.localdate()
        r = self.client.post('/portal/zamow/', {'termin': (dzis - timedelta(days=1)).isoformat()}, **I)
        self.assertIn('termin', r.json()['props']['bledy'])
        self.client.post('/portal/zamow/', {}, content_type='application/json')
        self.assertFalse(Zapytanie.objects.exists())
        d = {'termin': (dzis + timedelta(days=30)).isoformat(), 'uczestnicy': 40, 'atrakcje': ['Urodziny', '<script>'],
             'wiadomosc': 'Turnus rodzinny', 'klucz': 'k-1'}
        self.client.post('/portal/zamow/', d, content_type='application/json')
        self.client.post('/portal/zamow/', d, content_type='application/json')  # podwójny klik = jedno zapytanie
        z = Zapytanie.objects.get()
        self.assertEqual((z.organizator, z.zrodlo, z.obiekt, z.email, z.atrakcje), (self.mewa, 'portal', 'Hotel Mewa', 'Ola@Mewa.pl', ['Urodziny']))
        self.assertEqual(self.client.get('/portal/', **I).json()['props']['zapytania'][0]['id'], z.pk)

    def test_smieci_w_tresci_bez_500(self):
        self.wejdz()
        for url in ('/portal/zamow/', f'/portal/wydarzenia/{self.e.pk}/', '/portal/logowanie/'):
            for body in ('{zly json', '[1,2]', '"tekst"'):
                with self.subTest(url=url, body=body):
                    self.assertIn(self.client.post(url, body, content_type='application/json').status_code, (200, 302))

    def test_koordynator_dodaje_osobe_link_i_powiadomienie(self):
        self.client.force_login(User.objects.create_user('szef', password='x', role=Role.OWNER))
        self.client.post('/kontakty/nowy/', {'organizer': self.mewa.pk, 'imie': 'Kierownik', 'email': 'kier@mewa.pl', 'powiadomienia': 'on'})
        self.assertEqual(mail.outbox[-1].to, ['kier@mewa.pl'])
        r = self.client.post('/kontakty/nowy/', {'organizer': self.mewa.pk, 'imie': 'Dubel', 'email': 'OLA@mewa.pl'}, **I)
        self.assertEqual(OsobaOrganizatora.objects.filter(organizer=self.mewa, email__iexact='ola@mewa.pl').count(), 1)
        self.assertIn('już na liście', str(r.json()['props']))
        n = len(mail.outbox)
        self.client.post(f'/wydarzenia/{self.e.pk}/wiadomosc/', {'tresc': 'Potwierdzamy', 'dla_wszystkich': 'on'})
        self.assertEqual(sorted(mail.outbox[n].to), ['Ola@Mewa.pl', 'kier@mewa.pl'])
        self.client.post(f'/wydarzenia/{self.e.pk}/wiadomosc/', {'tresc': 'tylko zespół'})
        self.assertEqual(len(mail.outbox), n + 1)  # wewnętrzna: bez maila do hotelu
        self.assertEqual(self.client.get('/kontakty/').status_code, 200)
        self.assertTrue(self.client.get(f'/kontakty/{self.ola.pk}/usun/').json()['mozna'])

    def test_zaproszenie_dla_nowej_osoby_link_dla_bywalca(self):
        self.client.force_login(User.objects.create_user('szef', password='x', role=Role.OWNER))
        self.client.post(f'/kontakty/{self.ola.pk}/link/')
        m = mail.outbox[-1]
        self.assertIn('Zaproszenie do portalu', m.subject)
        self.assertIn('zamówicie termin', m.body)
        self.assertIn('/portal/logowanie/', m.body)
        OsobaOrganizatora.objects.filter(pk=self.ola.pk).update(link_wyslany=None, ostatnio=timezone.now())
        self.client.post(f'/kontakty/{self.ola.pk}/link/')
        self.assertIn('link do portalu', mail.outbox[-1].subject)
        self.assertNotIn('Zaproszenie', mail.outbox[-1].subject)

    def test_zapros_z_wykazu_wypelnia_hotel(self):
        self.client.force_login(User.objects.create_user('szef', password='x', role=Role.OWNER))
        pola = {p['nazwa']: p['wartosc'] for p in self.client.get(f'/kontakty/nowy/?organizator={self.mewa.pk}', **I).json()['props']['pola']}
        self.assertEqual(str(pola['organizer']), str(self.mewa.pk))
        for zle in ('abc', '1 OR 1=1', ''):  # śmieci w adresie: pusty formularz, nie 500
            self.assertEqual(self.client.get(f'/kontakty/nowy/?organizator={zle}').status_code, 200)

    def test_wykaz_wspolpracy(self):
        self.client.force_login(User.objects.create_user('szef', password='x', role=Role.OWNER))
        Organizer.objects.filter(pk=self.obcy.pk).update(status='key')
        Organizer.objects.filter(pk=self.mewa.pk).update(status='dormant')
        OsobaOrganizatora.objects.create(organizer=self.mewa, imie='Kierownik', email='k@mewa.pl', ostatnio=timezone.now())
        p = self.client.get('/organizatorzy/', **I).json()['props']
        self.assertIn('W portalu', p['kolumny'])
        nazwy = [w['komorki'][0] for w in p['wiersze']]
        self.assertLess(nazwy.index('Hotel Obcy'), nazwy.index('Hotel Mewa'))  # kluczowy przed uśpionym
        mewa = next(w for w in p['wiersze'] if w['komorki'][0] == 'Hotel Mewa')
        self.assertTrue(mewa['komorki'][-1].startswith('2 · ostatnio '))
        self.assertEqual(mewa['komorki'][5], '1')  # wydarzenia liczone raz mimo złączenia z osobami
        self.assertEqual(mewa['akcje'][0]['url'], f'/kontakty/nowy/?organizator={self.mewa.pk}')

    def test_animator_nie_zarzadza_osobami_klientow(self):
        self.client.force_login(User.objects.create_user('a', password='x', role=Role.ANIMATOR))
        self.assertEqual(self.client.get('/kontakty/').status_code, 403)
        self.assertEqual(self.client.post(f'/kontakty/{self.ola.pk}/link/').status_code, 403)

    @override_settings(PORTAL_ORGANIZATORA=False)
    def test_flaga_wylaczona_to_404(self):
        self.client.force_login(User.objects.create_user('szef', password='x', role=Role.OWNER))
        for url in ('/portal/', '/portal/logowanie/', f'/portal/wejdz/{utworz_link(self.ola)}/', '/kontakty/', '/kontakty/nowy/'):
            self.assertEqual(self.client.get(url).status_code, 404, url)
        self.assertEqual(self.client.post(f'/kontakty/{self.ola.pk}/link/').status_code, 404)
