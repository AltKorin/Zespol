from django.db import models
from simple_history.models import HistoricalRecords


class StatusZapytania(models.TextChoices):
    NOWE = 'nowe', 'Nowe'
    W_TOKU = 'w_toku', 'W rozmowie'
    WYDARZENIE = 'wydarzenie', 'Zamienione na wydarzenie'
    ODRZUCONE = 'odrzucone', 'Odrzucone'


class Zapytanie(models.Model):
    """Zapytanie z formularza na stronie (np. animacje.sudomie.pl → chat_proxy → POST /api/zapytania/).
    Osobno od wydarzenia: szkic wydarzenia świeciłby jako „bez obsady”, zanim termin jest potwierdzony."""
    klucz = models.CharField('klucz idempotencji', max_length=64, unique=True)
    utworzono = models.DateTimeField(auto_now_add=True)
    zrodlo = models.CharField('źródło', max_length=60, blank=True)
    imie = models.CharField('imię i nazwisko', max_length=100)
    email = models.EmailField('e-mail')
    telefon = models.CharField('telefon', max_length=30, blank=True)
    obiekt = models.CharField('obiekt / firma', max_length=140, blank=True)
    miejscowosc = models.CharField('miejscowość', max_length=60, blank=True)
    termin = models.DateField('termin', null=True, blank=True)
    uczestnicy = models.PositiveIntegerField('liczba uczestników', null=True, blank=True)
    atrakcje = models.JSONField('atrakcje', default=list, blank=True)
    wiadomosc = models.TextField('wiadomość', blank=True)
    status = models.CharField(max_length=12, choices=StatusZapytania.choices, default=StatusZapytania.NOWE)
    organizator = models.ForeignKey('organizers.Organizer', null=True, blank=True, on_delete=models.SET_NULL, related_name='zapytania')
    wydarzenie = models.ForeignKey('events.Event', null=True, blank=True, on_delete=models.SET_NULL, related_name='zapytania')

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'zapytanie'
        verbose_name_plural = 'zapytania'
        ordering = ['-utworzono']

    def __str__(self):
        return f'{self.obiekt or self.imie} — {self.termin or "bez daty"}'
