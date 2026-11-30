"""Zapytania ze strony.

Prawa:
- przyjmij(d) jest idempotentne po kluczu: przyjmij(d) dwa razy = jedno zapytanie, ten sam pk, drugi raz utworzone=False.
- przyjmij() nie wywraca się na znakach, których baza nie przyjmuje (NUL) — usuwa je.
- przyjmij() nigdy nie zapisuje niepoprawnych danych (pusty klucz/imię, zły e-mail, termin w przeszłości) — rzuca BledneZapytanie.
- zamien_na_organizatora(z) nie tworzy duplikatu: ten sam e-mail (bez względu na wielkość liter) = ten sam organizator.
"""
import json
from functools import lru_cache

from django import forms
from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.organizers.models import Organizer, OrganizerType

from .models import StatusZapytania, Zapytanie


@lru_cache
def _zrodla():
    return json.loads((settings.BASE_DIR / 'data' / 'zrodla.json').read_text('utf-8'))


def zrodlo_nazwa(zrodlo):
    """Nazwa źródła ze słownika data/zrodla.json; nieznane źródło pokazuje się jak jest."""
    return _zrodla().get(zrodlo, zrodlo)


class BledneZapytanie(ValueError):
    def __init__(self, bledy):
        super().__init__('; '.join(f'{k}: {" ".join(v)}' for k, v in bledy.items()))
        self.bledy = bledy


class ZapytanieForm(forms.ModelForm):
    atrakcje = forms.JSONField(required=False)

    class Meta:
        model = Zapytanie
        fields = ['klucz', 'zrodlo', 'imie', 'email', 'telefon', 'obiekt', 'miejscowosc', 'termin', 'uczestnicy', 'atrakcje', 'wiadomosc']

    def clean_klucz(self):
        k = (self.cleaned_data.get('klucz') or '').strip()
        if not k:
            raise forms.ValidationError('Brak klucza.')
        return k

    def clean_imie(self):
        v = ' '.join((self.cleaned_data.get('imie') or '').split())
        if not v:
            raise forms.ValidationError('Podaj imię.')
        return v

    def clean_termin(self):
        t = self.cleaned_data.get('termin')
        if t and t < timezone.localdate():
            raise forms.ValidationError('Termin jest w przeszłości.')
        return t

    def clean_uczestnicy(self):
        n = self.cleaned_data.get('uczestnicy')
        if n is not None and not 1 <= n <= 5000:
            raise forms.ValidationError('Liczba uczestników poza zakresem.')
        return n

    def clean_atrakcje(self):
        a = self.cleaned_data.get('atrakcje') or []
        if not isinstance(a, list) or len(a) > 20 or any(not isinstance(x, str) or len(x) > 80 for x in a):
            raise forms.ValidationError('Atrakcje: lista nazw.')
        return [x.strip() for x in a if x.strip()]


def _bez_nul(v):
    """Postgres nie przyjmuje znaku NUL w tekście ani w JSON (DataError → 500) — znalazł to Hypothesis."""
    if isinstance(v, str):
        return v.replace('\x00', '')
    if isinstance(v, list):
        return [_bez_nul(x) for x in v]
    return v


def przyjmij(dane):
    """Zwraca (zapytanie, utworzone)."""
    dane = {k: _bez_nul(v) for k, v in dane.items()}
    klucz = str(dane.get('klucz') or '').strip()
    if klucz and (z := Zapytanie.objects.filter(klucz=klucz).first()):
        return z, False
    form = ZapytanieForm({**dane, 'klucz': klucz})
    if not form.is_valid():
        raise BledneZapytanie({k: [str(e) for e in v] for k, v in form.errors.items()})
    try:
        with transaction.atomic():
            return form.save(), True
    except IntegrityError:  # równoległe wysłanie tego samego klucza
        return Zapytanie.objects.get(klucz=klucz), False


def zamien_na_organizatora(z):
    if z.organizator_id:
        return z.organizator
    org = Organizer.objects.filter(email__iexact=z.email).first() or Organizer.objects.create(
        name=z.obiekt or z.imie, type=OrganizerType.HOTEL if z.obiekt else OrganizerType.PRIVATE,
        contact_person=z.imie, email=z.email, phone=z.telefon, city=z.miejscowosc)
    z.organizator = org
    if z.status == StatusZapytania.NOWE:
        z.status = StatusZapytania.W_TOKU
    z.save(update_fields=['organizator', 'status'])
    return org


def podpowiedz_wydarzenia(z):
    """Wartości startowe formularza wydarzenia z zapytania (koordynator i tak je sprawdza przed zapisem)."""
    start = f'{z.termin:%Y-%m-%d}T10:00' if z.termin else ''
    koniec = f'{z.termin:%Y-%m-%d}T12:00' if z.termin else ''
    opis = '\n'.join(x for x in (
        f'Z zapytania ze strony ({z.utworzono:%d.%m.%Y}): {z.imie}, {z.email}, {z.telefon}'.rstrip(', '),
        f'Atrakcje: {", ".join(z.atrakcje)}' if z.atrakcje else '', z.wiadomosc) if x)
    return {'title': ' + '.join(z.atrakcje[:2]) + (f' — {z.obiekt}' if z.obiekt else '') if z.atrakcje else (z.obiekt or z.imie),
            'organizer': z.organizator_id, 'start': start, 'end': koniec, 'city': z.miejscowosc, 'venue_name': z.obiekt,
            'kids_count': z.uczestnicy, 'internal_note': opis}


class ZapytanieRecznieForm(forms.ModelForm):
    """Zapytanie przyjęte telefonicznie / mailem — ten sam ekran co zapytania ze strony."""
    atrakcje = forms.MultipleChoiceField(label='atrakcje', required=False)

    class Meta:
        model = Zapytanie
        fields = ['imie', 'email', 'telefon', 'obiekt', 'miejscowosc', 'termin', 'uczestnicy', 'atrakcje', 'wiadomosc']
        widgets = {'telefon': forms.TextInput(attrs={'type': 'tel'})}

    def __init__(self, *args, **kwargs):
        from config.branza import biezaca
        super().__init__(*args, **kwargs)
        nazwy = [r['nazwa'] for r in biezaca()['rodzaje']]
        nazwy += [a for a in (self.instance.atrakcje or []) if a not in nazwy]  # atrakcje ze strony spoza słownika zostają
        self.fields['atrakcje'].choices = [(n, n) for n in nazwy]
        self.fields['uczestnicy'].min_value = 1

    def clean_uczestnicy(self):
        n = self.cleaned_data.get('uczestnicy')
        if n is not None and not 1 <= n <= 5000:
            raise forms.ValidationError('Podaj liczbę od 1 do 5000.')
        return n

    def save(self, commit=True):
        import uuid
        z = super().save(commit=False)
        if not z.pk:
            z.klucz, z.zrodlo = f'reczne-{uuid.uuid4().hex}', 'telefon / mail'
        if commit:
            z.save()
        return z
