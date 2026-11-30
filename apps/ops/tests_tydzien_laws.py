"""Prawa z docstringu apps/ops/queries.py::tydzien_bloki, sprawdzane na losowych dniach (Hypothesis) + widok tygodnia."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from hypothesis import example, given, strategies as st

from apps.accounts.models import Role, User
from apps.events.models import Event
from apps.organizers.models import Organizer

from .queries import tydzien_bloki

WAW = ZoneInfo('Europe/Warsaw')
DZIEN = datetime(2026, 12, 7, tzinfo=WAW)
wydarzenie = st.tuples(st.integers(0, 24 * 60 - 1), st.integers(1, 16 * 60)).map(
    lambda t: (DZIEN + timedelta(minutes=t[0]), DZIEN + timedelta(minutes=t[0] + t[1])))


class PrawaTygodnia(SimpleTestCase):
    @given(st.lists(wydarzenie, max_size=12), st.integers(0, 12), st.integers(13, 24))
    @example([(DZIEN + timedelta(hours=23), DZIEN + timedelta(hours=26))], 8, 21)  # po północy i poza osią
    @example([(DZIEN + timedelta(hours=5), DZIEN + timedelta(hours=6))], 8, 21)    # przed osią
    @example([(DZIEN + timedelta(minutes=402), DZIEN + timedelta(minutes=1260))], 5, 21)  # CI: top+height = 100,01
    def test_bloki_na_osi_i_bez_kolizji_torow(self, wyd, h0, h1):
        bloki = tydzien_bloki([(s, k, {'i': i}) for i, (s, k) in enumerate(wyd)], h0, h1)
        self.assertEqual(len(bloki), len(wyd))
        for b in bloki:
            self.assertGreaterEqual(b['top'], 0)
            self.assertGreaterEqual(b['height'], 3)
            self.assertLessEqual(b['top'] + b['height'], 100.001)
            self.assertTrue(0 <= b['tor'] < b['torow'])
        for x in bloki:
            for y in bloki:
                sx, kx = wyd[x['i']]
                sy, ky = wyd[y['i']]
                if x is not y and sx < ky and sy < kx:
                    self.assertNotEqual(x['tor'], y['tor'])

    def test_godzina_lokalna_nie_utc(self):
        s = datetime(2026, 7, 1, 10, 0, tzinfo=WAW)  # lato: UTC+2
        b, = tydzien_bloki([(timezone.localtime(s), timezone.localtime(s + timedelta(hours=2)), {})], 8, 20)
        self.assertEqual((b['top'], b['height']), (16.67, 16.67))


class WidokTygodnia(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_user('szef', password='x', role=Role.OWNER))
        org = Organizer.objects.create(name='Hotel')
        s = datetime(2026, 12, 9, 10, 0, tzinfo=WAW)  # środa
        Event.objects.create(title='Urodziny', organizer=org, start=s, end=s + timedelta(hours=2), required_animators=1)

    def test_tydzien_od_poniedzialku_z_wydarzeniem_w_srode(self):
        p = self.client.get('/kalendarz/?widok=tydzien&od=2026-12-10', HTTP_X_INERTIA='true').json()
        self.assertEqual(p['component'], 'KalendarzTydzien')
        p = p['props']
        self.assertEqual(p['od'], '2026-12-07')
        self.assertEqual([d['data'] for d in p['dni']][2], '2026-12-09')
        self.assertEqual([len(d['wydarzenia']) for d in p['dni']], [0, 0, 1, 0, 0, 0, 0])
        self.assertEqual((p['poprzedni'], p['nastepny']), ('2026-11-30', '2026-12-14'))

    def test_zly_parametr_od_to_biezacy_tydzien(self):
        dzis = timezone.localdate()
        for od in ('zle', '2026-13-01', '9999-12-31', '<script>'):
            with self.subTest(od=od):
                p = self.client.get(f'/kalendarz/?widok=tydzien&od={od}', HTTP_X_INERTIA='true').json()['props']
                self.assertEqual(p['od'], (dzis - timedelta(days=dzis.weekday())).isoformat())
