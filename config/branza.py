"""Słownik branży (data/branze.json): nazwy, słownictwo i rodzaje zleceń. Zmiana branży = zmienna BRANZA,
nowa branża = nowy wpis w pliku, bez zmian kodu."""
import json
from functools import lru_cache

from django.conf import settings

WYMAGANE = {'marka', 'wykonawca', 'zlecenie', 'uczestnicy', 'rodzaje', 'umiejetnosci'}


@lru_cache
def wszystkie():
    with open(settings.BASE_DIR / 'data' / 'branze.json', encoding='utf-8') as f:
        return json.load(f)


def sprawdz(nazwa, dane):
    """Rzuca ValueError, gdy wpis branży jest niekompletny albo ma powtórzone rodzaje."""
    brak = WYMAGANE - dane.keys()
    if brak:
        raise ValueError(f'branża {nazwa}: brak pól {sorted(brak)}')
    ids = [r['id'] for r in dane['rodzaje']]
    if not ids or len(ids) != len(set(ids)) or any(not i or len(i) > 20 for i in ids):
        raise ValueError(f'branża {nazwa}: rodzaje muszą mieć unikalne, niepuste id do 20 znaków')
    return dane


def biezaca():
    nazwa = settings.BRANZA
    if nazwa not in wszystkie():
        raise ValueError(f'nieznana branża BRANZA={nazwa!r}; dostępne: {sorted(wszystkie())}')
    return sprawdz(nazwa, wszystkie()[nazwa])


def rodzaje_choices():
    return [(r['id'], r['nazwa']) for r in biezaca()['rodzaje']]


def rodzaj_nazwa(kind):
    """Nazwa rodzaju do wyświetlenia; rodzaj spoza słownika (np. po zmianie branży) pokazuje się jako id."""
    return dict(rodzaje_choices()).get(kind, kind)
