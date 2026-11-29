"""Hak SSO: rola z Konta → rola w panelu (prawa w apps/accounts/sso.py)."""
from hypothesis.extra.django import TestCase
from hypothesis import given, strategies as st

from .models import AnimatorProfile, Role, User
from .sso import rola_z_firm, role_z_konta


class RoleZKonta(TestCase):
    def test_mapowanie_i_profil_wykonawcy(self):
        u = User.objects.create_user('k', role=Role.OWNER)
        role_z_konta(u, [{'id': '1', 'rola': 'wykonawca'}])
        u.refresh_from_db()
        self.assertEqual(u.role, Role.ANIMATOR)
        self.assertTrue(AnimatorProfile.objects.filter(user=u).exists())
        role_z_konta(u, [{'id': '1', 'rola': 'koordynator'}])
        u.refresh_from_db()
        self.assertEqual(u.role, Role.COORDINATOR)

    def test_najszersza_rola_z_wielu_firm(self):
        self.assertEqual(rola_z_firm([{'rola': 'wykonawca'}, {'rola': 'wlasciciel'}]), Role.OWNER)

    @given(st.lists(st.fixed_dictionaries({'rola': st.text(max_size=15)}), max_size=4))
    def test_nieznana_rola_nigdy_nie_daje_wiecej_niz_wykonawca(self, firmy):
        znane = {'wlasciciel', 'koordynator'}
        if not any(f['rola'] in znane for f in firmy):
            self.assertEqual(rola_z_firm(firmy), Role.ANIMATOR)
