"""Usuwanie rzeczy z panelu — zawsze z czytelnym skutkiem, nigdy cichy błąd.

Prawa:
- ocen(obj) niczego nie zmienia w bazie; zwraca {'mozna', 'tekst', 'zamiast'}.
- usun(obj) usuwa tylko, gdy ocen(obj)['mozna']; inaczej rzuca Zablokowane z tym samym tekstem.
- rzeczy z historią (przydziały, faktury, wypłaty) nie znikają: zespół i osoba → ukryj/wyłącz,
  organizator → uśpiony, wydarzenie → odwołaj. Historia rozliczeń zostaje nietknięta.
"""
from django.db import transaction

from apps.accounts.models import User
from apps.billing.models import Invoice, InvoiceStatus, Payout, PayoutStatus
from apps.events.models import Equipment, Event, EventStatus
from apps.organizers.models import Organizer, OrganizerStatus, OsobaOrganizatora
from apps.teams.models import Skill, Team
from apps.zapytania.models import Zapytanie


class Zablokowane(Exception):
    pass


def _l(n, jeden, kilka, wiele):
    if n == 1:
        return f'1 {jeden}'
    return f'{n} {kilka if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else wiele}'


def _wydarzenie(e):
    if e.invoices.exists() or e.status in (EventStatus.DONE, EventStatus.SETTLED):
        return False, 'Wydarzenie ma raport albo fakturę — zostaje w historii. Możesz je odwołać.', 'odwolaj'
    n = e.assignments.count()
    return True, f'Usunie też {_l(n, "przydział", "przydziały", "przydziałów")} i wiadomości do tego wydarzenia.', None


def _organizator(o):
    n = o.events.count() + o.invoices.count()
    if n:
        return False, (f'Organizator ma {_l(o.events.count(), "wydarzenie", "wydarzenia", "wydarzeń")} '
                       f'i {_l(o.invoices.count(), "fakturę", "faktury", "faktur")} — zostaje w historii. '
                       'Możesz oznaczyć go jako uśpionego.'), 'uspij'
    return True, 'Organizator nie ma wydarzeń ani faktur — zniknie całkowicie.', None


def _zespol(t):
    if t.assignments.exists() or t.payouts.exists():
        return False, 'Zespół ma historię zleceń i wypłat — zostaje w historii. Możesz go ukryć.', 'ukryj'
    return True, f'{_l(t.members.count(), "osoba zostanie", "osoby zostaną", "osób zostanie")} bez tego zespołu.', None


def _osoba(u):
    if u.assignments.exists() or u.payouts.exists():
        return False, 'Ta osoba ma historię zleceń i wypłat — zostaje w historii. Możesz wyłączyć jej konto.', 'wylacz'
    return True, 'Konto, członkostwo w zespołach i niedostępności zostaną usunięte.', None


def _umiejetnosc(s):
    return True, (f'Zdejmie umiejętność z {_l(s.animators.count(), "osoby", "osób", "osób")}, '
                  f'{_l(s.teams.count(), "zespołu", "zespołów", "zespołów")} i '
                  f'{_l(s.required_for_events.count(), "wydarzenia", "wydarzeń", "wydarzeń")}.'), None


def _sprzet(q):
    if q.bookings.exists():
        return False, f'Sprzęt jest przypisany do {_l(q.bookings.count(), "wydarzenia", "wydarzeń", "wydarzeń")} — najpierw zdejmij go z wydarzeń.', None
    return True, 'Sprzęt zniknie z listy.', None


def _osoba_klienta(o):
    n = o.wiadomosci.count()
    return True, ('Osoba od razu straci dostęp do portalu (link i otwarte sesje przestaną działać).'
                  + (f' Jej {_l(n, "wiadomość zostaje", "wiadomości zostają", "wiadomości zostają")} przy wydarzeniach.' if n else '')), None


def _zapytanie(z):
    if z.wydarzenie_id:
        return True, 'Zapytanie zniknie z listy; wydarzenie utworzone z niego zostaje.', None
    return True, 'Zapytanie zniknie z listy. Jeśli klient jeszcze czeka na odpowiedź, lepiej je odrzucić.', None


def _faktura(i):
    if i.status == InvoiceStatus.PAID:
        return False, 'Faktura jest opłacona — zostaje w historii rozliczeń.', None
    if i.status == InvoiceStatus.CANCELLED:
        return False, 'Faktura jest już anulowana — zostaje w historii rozliczeń.', None
    return False, 'Faktury nie kasujemy (historia rozliczeń). Możesz ją anulować.', 'anuluj_fakture'


def _wyplata(p):
    if p.status != PayoutStatus.TO_APPROVE:
        return False, 'Wypłata jest zatwierdzona albo wypłacona — zostaje w historii rozliczeń.', None
    return True, f'Wypłata ({p.team or p.animator}, {p.period_month:%m.%Y}) zniknie razem z listą ujętych w niej zleceń.', None


REGULY = {OsobaOrganizatora: _osoba_klienta, Zapytanie: _zapytanie, Invoice: _faktura, Payout: _wyplata, Event: _wydarzenie, Organizer: _organizator, Team: _zespol, User: _osoba, Skill: _umiejetnosc, Equipment: _sprzet}

ZAMIAST = {  # akcja zastępcza: (etykieta przycisku, funkcja)
    'odwolaj': ('Odwołaj wydarzenie', lambda e: Event.objects.filter(pk=e.pk).update(status=EventStatus.CANCELLED)),
    'uspij': ('Oznacz jako uśpiony', lambda o: Organizer.objects.filter(pk=o.pk).update(status=OrganizerStatus.DORMANT)),
    'ukryj': ('Ukryj zespół', lambda t: Team.objects.filter(pk=t.pk).update(is_active=False)),
    'wylacz': ('Wyłącz konto', lambda u: User.objects.filter(pk=u.pk).update(is_active=False)),
    'anuluj_fakture': ('Anuluj fakturę', lambda i: Invoice.objects.filter(pk=i.pk).update(status=InvoiceStatus.CANCELLED)),
}


def ocen(obj):
    mozna, tekst, zamiast = REGULY[type(obj)](obj)
    return {'mozna': mozna, 'tekst': tekst,
            'zamiast': {'akcja': zamiast, 'etykieta': ZAMIAST[zamiast][0]} if zamiast else None}


@transaction.atomic
def usun(obj):
    o = ocen(obj)
    if not o['mozna']:
        raise Zablokowane(o['tekst'])
    obj.delete()


def wykonaj_zamiast(obj, akcja):
    """Akcja zastępcza, ale tylko ta, którą ocen() faktycznie proponuje dla tego obiektu."""
    o = ocen(obj)
    if not o['zamiast'] or o['zamiast']['akcja'] != akcja:
        raise Zablokowane('Ta akcja nie jest dostępna dla tej rzeczy.')
    ZAMIAST[akcja][1](obj)
