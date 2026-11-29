"""Audyt dodaj/zmień/usuń (CLAUDE.md): faktury, wypłaty, zapytania ręczne, konta i role, stawka, wiadomości, ilość sprzętu."""
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.billing.models import Invoice, InvoiceStatus, Payout, PayoutStatus
from apps.comms.models import Message
from apps.events.models import Assignment, AssignmentStatus, Equipment, EquipmentBooking, Event
from apps.organizers.models import Organizer
from apps.teams.models import Team
from apps.zapytania.models import Zapytanie

J = 'application/json'


class AudytCrud(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.wl = User.objects.create_user('wl', password='x', role=Role.OWNER)
        cls.ko = User.objects.create_user('ko', password='x', role=Role.COORDINATOR)
        cls.org = Organizer.objects.create(name='Hotel', email='h@example.pl')
        cls.team = Team.objects.create(name='T', slug='t', color='#000000', color_tint='#EEEEEE', color_text='#000000')
        s = timezone.now() + timedelta(days=3)
        cls.e = Event.objects.create(title='E', organizer=cls.org, start=s, end=s + timedelta(hours=2))

    def setUp(self):
        self.client.force_login(self.ko)

    def test_faktura_dodaj_zmien_anuluj_nigdy_nie_kasuj(self):
        self.client.post('/faktury/nowy/', {'organizer': self.org.pk, 'amount_net': '-5', 'vat_rate': 23}, content_type=J)
        self.assertFalse(Invoice.objects.exists())
        self.client.post('/faktury/nowy/', {'organizer': self.org.pk, 'events': [str(self.e.pk)], 'amount_net': '900', 'vat_rate': 23}, content_type=J)
        f = Invoice.objects.get()
        self.assertEqual((f.status, f.number), (InvoiceStatus.TO_ISSUE, None))
        self.client.post(f'/faktury/{f.pk}/zmien/', {'organizer': self.org.pk, 'amount_net': '950', 'vat_rate': 8,
                         'issue_date': '2026-12-10', 'due_date': '2026-12-01'}, content_type=J)
        f.refresh_from_db()
        self.assertEqual(f.amount_net, 900)  # termin przed wystawieniem odrzucony
        self.client.post(f'/faktury/{f.pk}/usun/', {}, content_type=J)
        self.assertTrue(Invoice.objects.filter(pk=f.pk).exists())
        self.client.post(f'/faktury/{f.pk}/usun/', {'zamiast': 'anuluj_fakture'}, content_type=J)
        f.refresh_from_db()
        self.assertEqual(f.status, InvoiceStatus.CANCELLED)

    def test_oplacona_faktura_nie_do_anulowania(self):
        f = Invoice.objects.create(organizer=self.org, amount_net=1, status=InvoiceStatus.PAID)
        self.client.post(f'/faktury/{f.pk}/usun/', {'zamiast': 'anuluj_fakture'}, content_type=J)
        f.refresh_from_db()
        self.assertEqual(f.status, InvoiceStatus.PAID)

    def test_wyplata_zespol_albo_osoba_i_zmiany_tylko_przed_zatwierdzeniem(self):
        self.client.post('/wyplaty/nowy/', {'period_month': '2026-11-15', 'amount': '100'}, content_type=J)
        self.assertFalse(Payout.objects.exists())  # ani zespół, ani osoba
        self.client.post('/wyplaty/nowy/', {'period_month': '2026-11-15', 'team': self.team.pk, 'amount': '100'}, content_type=J)
        p = Payout.objects.get()
        self.assertEqual(p.period_month.day, 1)
        Payout.objects.filter(pk=p.pk).update(status=PayoutStatus.APPROVED)
        self.client.post(f'/wyplaty/{p.pk}/zmien/', {'period_month': '2026-11-01', 'team': self.team.pk, 'amount': '999'}, content_type=J)
        self.client.post(f'/wyplaty/{p.pk}/usun/', {}, content_type=J)
        p.refresh_from_db()
        self.assertEqual(p.amount, 100)

    def test_zapytanie_reczne_dodaj_zmien(self):
        self.client.post('/zapytania/nowy/', {'imie': 'Pani z telefonu', 'email': 'p@example.pl', 'atrakcje': ['Archery tag'],
                         'uczestnicy': 20}, content_type=J)
        z = Zapytanie.objects.get()
        self.assertTrue(z.klucz.startswith('reczne-'))
        self.client.post(f'/zapytania/{z.pk}/zmien/', {'imie': 'Pani z telefonu', 'email': 'p@example.pl', 'atrakcje': ['Ognisko i wieczór tematyczny'],
                         'uczestnicy': 0}, content_type=J)
        z.refresh_from_db()
        self.assertEqual(z.atrakcje, ['Archery tag'])  # 0 osób odrzucone

    def test_koordynator_nie_nadaje_wlasciciela_nie_rusza_wlasciciela_ani_siebie(self):
        self.client.post('/osoby/nowy/', {'username': 'nowy', 'password': 'Silne-Haslo-2026', 'role': Role.OWNER, 'is_active': True}, content_type=J)
        self.assertFalse(User.objects.filter(username='nowy').exists())
        self.client.post('/osoby/nowy/', {'username': 'nowy', 'password': 'Silne-Haslo-2026', 'role': Role.COORDINATOR, 'is_active': True}, content_type=J)
        self.assertEqual(User.objects.get(username='nowy').role, Role.COORDINATOR)
        self.assertEqual(self.client.get(f'/osoby/{self.wl.pk}/zmien/').status_code, 404)
        self.assertEqual(self.client.post(f'/osoby/{self.wl.pk}/usun/', {}, content_type=J).status_code, 404)
        self.assertEqual(self.client.post(f'/osoby/{self.ko.pk}/usun/', {}, content_type=J).status_code, 404)

    def test_wlasciciel_moze_nadac_wlasciciela(self):
        self.client.force_login(self.wl)
        self.client.post('/osoby/nowy/', {'username': 'wspolnik', 'password': 'Silne-Haslo-2026', 'role': Role.OWNER, 'is_active': True}, content_type=J)
        self.assertEqual(User.objects.get(username='wspolnik').role, Role.OWNER)

    def test_stawka_przydzialu(self):
        a = Assignment.objects.create(event=self.e, team=self.team, status=AssignmentStatus.PROPOSED, respond_by=timezone.now() + timedelta(hours=5))
        for zla in ('abc', '-10', '1e9'):
            self.client.post(f'/przydzialy/{a.pk}/stawka/', {'stawka': zla}, content_type=J)
        a.refresh_from_db()
        self.assertIsNone(a.fee)
        self.client.post(f'/przydzialy/{a.pk}/stawka/', {'stawka': '250,5'}, content_type=J)
        a.refresh_from_db()
        self.assertEqual(str(a.fee), '250.50')

    def test_wiadomosc_usun_i_ilosc_sprzetu(self):
        m = Message.objects.create(event=self.e, author=self.ko, body='x')
        self.client.post(f'/wydarzenia/{self.e.pk}/wiadomosc/', {'usun': m.pk}, content_type=J)
        self.assertFalse(Message.objects.exists())
        q = Equipment.objects.create(name='Łuki', total_qty=10)
        self.client.post(f'/wydarzenia/{self.e.pk}/sprzet/', {'equipment_id': q.pk, 'qty': 2}, content_type=J)
        self.client.post(f'/wydarzenia/{self.e.pk}/sprzet/', {'equipment_id': q.pk, 'qty': 50}, content_type=J)
        self.assertEqual(list(EquipmentBooking.objects.values_list('qty', flat=True)), [10])  # jedna rezerwacja, ilość ≤ stan
