"""Formularz Django → opis pól dla Reacta (pages/Formularz.tsx) i dane z żądania Inertii (JSON) → formularz.
Walidacja zostaje w formularzach Django; React tylko rysuje pola i błędy."""
import json
from decimal import Decimal

from django import forms

TYPY = [  # kolejność ma znaczenie: podklasy przed klasami bazowymi
    (forms.ModelMultipleChoiceField, 'wiele'), (forms.MultipleChoiceField, 'wiele'),
    (forms.ModelChoiceField, 'wybor'), (forms.ChoiceField, 'wybor'),
    (forms.BooleanField, 'tak_nie'), (forms.SplitDateTimeField, 'data_czas'), (forms.DateTimeField, 'data_czas'),
    (forms.DateField, 'data'), (forms.EmailField, 'email'), (forms.DecimalField, 'liczba'),
    (forms.IntegerField, 'liczba'),
]
# Pusta lista wyboru → link „dodaj …” zamiast martwego pola (nowa instalacja nie ma jeszcze zespołów, sprzętu…).
DODAJ = {'teams.skill': ('/umiejetnosci/nowy/', 'Dodaj umiejętność'), 'teams.team': ('/zespoly/nowy/', 'Dodaj zespół'),
         'events.equipment': ('/sprzet/nowy/', 'Dodaj sprzęt'), 'organizers.organizer': ('/organizatorzy/nowy/', 'Dodaj klienta'),
         'accounts.user': ('/osoby/nowy/', 'Dodaj osobę'), 'events.event': ('/wydarzenia/nowe/', 'Dodaj wydarzenie')}
AUTOCOMPLETE = {'email': 'email', 'phone': 'tel', 'first_name': 'given-name', 'last_name': 'family-name',
                'city': 'address-level2', 'address': 'street-address', 'username': 'username'}


def _typ(pole):
    if isinstance(pole.widget, forms.Textarea):
        return 'tekst_dlugi'
    if getattr(pole.widget, 'input_type', '') in ('color', 'tel', 'password'):
        return pole.widget.input_type
    return next((t for klasa, t in TYPY if isinstance(pole, klasa)), 'tekst')


def _wartosc(form, nazwa, typ):
    v = form[nazwa].value()
    if typ == 'wiele':
        return [str(x) for x in (v or [])]
    if typ == 'tak_nie':
        return bool(v)
    if typ == 'data_czas' and hasattr(v, 'strftime'):
        from django.utils import timezone
        return timezone.localtime(v).strftime('%Y-%m-%dT%H:%M') if timezone.is_aware(v) else v.strftime('%Y-%m-%dT%H:%M')
    if typ == 'data' and hasattr(v, 'isoformat'):
        return v.isoformat()
    if isinstance(v, Decimal):
        return str(v)
    return '' if v is None else str(v)


def _dodaj(pole):
    qs = getattr(pole, 'queryset', None)
    d = DODAJ.get(qs.model._meta.label_lower) if qs is not None else None
    return {'url': d[0], 'etykieta': d[1]} if d else None


def pola(form):
    wynik = []
    for nazwa, pole in form.fields.items():
        typ = _typ(pole)
        wynik.append({
            'nazwa': nazwa, 'etykieta': str(pole.label or nazwa), 'typ': typ, 'wymagane': pole.required,
            'pomoc': str(pole.help_text or ''), 'wartosc': _wartosc(form, nazwa, typ),
            'opcje': [{'wartosc': str(k), 'nazwa': str(n)} for k, n in pole.choices if k != '']
                     if typ in ('wybor', 'wiele') else [],
            'bledy': [str(e) for e in form.errors.get(nazwa, [])],
            'autocomplete': AUTOCOMPLETE.get(nazwa, 'off'),
            'dodaj': _dodaj(pole) if typ in ('wybor', 'wiele') and not any(k != '' for k, _ in pole.choices) else None,
        })
    return wynik


def dane(request):
    """Inertia (axios) wysyła JSON; zwykły POST (np. testy) — formularz."""
    if request.content_type == 'application/json':
        return json.loads(request.body or b'{}')
    return request.POST
