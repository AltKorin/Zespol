"""Hak core_sso (SSO_PO_ZALOGOWANIU), wołany przy KAŻDYM logowaniu przez Konto sudomie.

Prawa:
- rola w panelu = rola z Konta dla produktu „zespol” (wlasciciel / koordynator / wykonawca); nieznana rola → wykonawca
  (najwęższe uprawnienia, nigdy przypadkowo szersze),
- przy kilku firmach liczy się najszersza rola (instalacja jednej firmy ma jedną: SSO_FIRMA),
- wykonawca ma profil (stawka, umiejętności), żeby od razu pojawić się w panelu koordynatora.
"""
from .models import AnimatorProfile, Role

ROLE = {'wlasciciel': Role.OWNER, 'koordynator': Role.COORDINATOR, 'wykonawca': Role.ANIMATOR}
KOLEJNOSC = [Role.OWNER, Role.COORDINATOR, Role.ANIMATOR]


def rola_z_firm(firmy):
    role = [ROLE.get(f.get('rola'), Role.ANIMATOR) for f in firmy] or [Role.ANIMATOR]
    return min(role, key=KOLEJNOSC.index)


def role_z_konta(user, firmy):
    rola = rola_z_firm(firmy)
    if user.role != rola:
        user.role = rola
        user.save(update_fields=['role'])
    if rola == Role.ANIMATOR:
        AnimatorProfile.objects.get_or_create(user=user)
