from django.conf import settings
from django.db import models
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
