import secrets

from django.conf import settings
from django.db import models
from django.db.models.functions import Lower
from simple_history.models import HistoricalRecords


class OrganizerType(models.TextChoices):
    PRIVATE = 'private', 'Klient prywatny'
    COMPANY = 'company', 'Firma'
    SCHOOL = 'school', 'Przedszkole / szkoła'
    HOTEL = 'hotel', 'Hotel'
    INSTITUTION = 'institution', 'Instytucja'


class OrganizerStatus(models.TextChoices):
    NEW = 'new', 'Nowy'
    ACTIVE = 'active', 'Aktywny'
    KEY = 'key', 'Kluczowy'
    DORMANT = 'dormant', 'Uśpiony'


class Organizer(models.Model):
    name = models.CharField('nazwa', max_length=140)
    type = models.CharField(max_length=20, choices=OrganizerType.choices, default=OrganizerType.PRIVATE)
    status = models.CharField(max_length=12, choices=OrganizerStatus.choices, default=OrganizerStatus.NEW)
    contact_person = models.CharField('osoba kontaktowa', max_length=100, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField('telefon', max_length=20, blank=True)
    tax_id = models.CharField('NIP', max_length=20, blank=True)
    address = models.CharField('adres', max_length=200, blank=True)
    city = models.CharField('miasto', max_length=60, blank=True)
    discount_pct = models.PositiveSmallIntegerField('rabat %', default=0)
    notes = models.TextField('ustalenia i notatki', blank=True)
    notes_updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    notes_updated_at = models.DateTimeField(null=True, blank=True)
    # Faza 2 — dostęp organizatora do własnego wydarzenia (portal klienta).
    portal_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='organizer_profile',
    )

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'organizator'
        verbose_name_plural = 'organizatorzy'
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def value_last_12_months(self):
        from django.db.models import Sum
        from django.utils import timezone

        since = timezone.now() - timezone.timedelta(days=365)
        return self.events.filter(start__gte=since).aggregate(total=Sum('price_net'))['total'] or 0


def _nowy_klucz():
    return secrets.token_urlsafe(24)


class OsobaOrganizatora(models.Model):
    """Osoba po stronie klienta (recepcja, kierownik hotelu) z dostępem do portalu przez link mailem.
    Nie jest kontem Django — nie ma dostępu do panelu ani telefonu. Zmiana `klucz` unieważnia jej linki i sesje."""
    organizer = models.ForeignKey(Organizer, on_delete=models.CASCADE, related_name='osoby', verbose_name='organizator')
    imie = models.CharField('imię i nazwisko', max_length=100)
    email = models.EmailField('e-mail')
    funkcja = models.CharField('funkcja', max_length=60, blank=True, help_text='np. recepcja, kierownik, eventy')
    powiadomienia = models.BooleanField('dostaje powiadomienia mailem', default=True)
    klucz = models.CharField(max_length=40, default=_nowy_klucz, editable=False)
    link_wyslany = models.DateTimeField(null=True, blank=True, editable=False)
    ostatnio = models.DateTimeField('ostatnio w portalu', null=True, blank=True, editable=False)
    utworzono = models.DateTimeField(auto_now_add=True)

    history = HistoricalRecords(excluded_fields=['klucz'])

    class Meta:
        verbose_name = 'osoba klienta'
        verbose_name_plural = 'osoby klientów'
        ordering = ['organizer__name', 'imie']
        constraints = [models.UniqueConstraint(Lower('email'), 'organizer', name='osoba_klienta_email_raz_na_obiekt',
                                              violation_error_message='Ta osoba (ten e-mail) jest już na liście tego klienta.')]

    def __str__(self):
        return f'{self.imie} ({self.organizer})'

    def uniewaznij(self):
        """Nowy klucz: stare linki i otwarte sesje przestają działać."""
        self.klucz = _nowy_klucz()
        self.save(update_fields=['klucz'])

