from datetime import timedelta

from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeBoundary, RangeOperators
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords


class TsTzRange(models.Func):
    """`tstzrange(start, end, bounds)` — Postgres nie ma wbudowanego wyrażenia
    Django do budowania range'a z dwóch kolumn (tylko z gotowego RangeField),
    a denormalizować przechowywany range obok start/end byłoby dublowaniem
    źródła prawdy. Używane wyłącznie przez ExclusionConstraint niżej (R4)."""

    function = 'TSTZRANGE'
    output_field = DateTimeRangeField()


class EventStatus(models.TextChoices):
    DRAFT = 'draft', 'Szkic'
    UNSTAFFED = 'unstaffed', 'Nieobsadzone'
    PROPOSED = 'proposed', 'Zaproponowane'
    CONFIRMED = 'confirmed', 'Potwierdzone'
    IN_PROGRESS = 'in_progress', 'W trakcie'
    DONE = 'done', 'Po wydarzeniu'
    SETTLED = 'settled', 'Rozliczone'
    CANCELLED = 'cancelled', 'Odwołane'


class Event(models.Model):
    title = models.CharField('tytuł', max_length=140)  # "Urodziny Zosi · 6 lat"
    kind = models.CharField('rodzaj', max_length=20, default='birthday')  # id ze słownika branży (config/branza.py)
    organizer = models.ForeignKey('organizers.Organizer', on_delete=models.PROTECT, related_name='events')
    start = models.DateTimeField('start')
    end = models.DateTimeField('koniec')
    venue_name = models.CharField('nazwa miejsca', max_length=140, blank=True)
    address = models.CharField('adres', max_length=200, blank=True)
    city = models.CharField('miasto', max_length=60, blank=True)
    kids_count = models.PositiveSmallIntegerField('liczba dzieci', null=True, blank=True)
    required_animators = models.PositiveSmallIntegerField('wymagani animatorzy', default=2)
    required_skills = models.ManyToManyField('teams.Skill', blank=True, related_name='required_for_events')
    price_net = models.DecimalField('cena netto', max_digits=9, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=14, choices=EventStatus.choices, default=EventStatus.DRAFT)
    organizer_note = models.TextField('notatka organizatora', blank=True)  # widoczne animatorom
    internal_note = models.TextField('notatka wewnętrzna', blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'wydarzenie'
        verbose_name_plural = 'wydarzenia'
        ordering = ['start']
        indexes = [
            models.Index(fields=['start']),
            models.Index(fields=['status', 'start']),
        ]
        constraints = [
            models.CheckConstraint(condition=models.Q(end__gt=models.F('start')), name='wydarzenie_koniec_po_starcie'),
        ]

    @property
    def kind_label(self):
        from config.branza import rodzaj_nazwa
        return rodzaj_nazwa(self.kind)

    def __str__(self):
        return self.title

    @property
    def staffed_count(self):
        return self.assignments.filter(status=AssignmentStatus.ACCEPTED, is_support=False).count()

    @property
    def is_unstaffed(self):
        """Brak pełnej obsady liczy się tylko dla wydarzeń, które jeszcze trwają albo są przed nami —
        minione, odwołane i rozliczone nie świecą alarmem (demo pokazywało stare wydarzenia na czerwono)."""
        if self.status in (EventStatus.DONE, EventStatus.SETTLED, EventStatus.CANCELLED) or self.end <= timezone.now():
            return False
        return self.staffed_count < self.required_animators

    @property
    def pending_confirmations(self):
        return self.assignments.filter(status=AssignmentStatus.PROPOSED, respond_by__gt=timezone.now())

    @property
    def report_overdue_days(self):
        report = getattr(self, 'report', None)
        if not report or report.submitted_at or timezone.now() <= report.due_at:
            return 0
        return (timezone.now() - report.due_at).days


class AssignmentStatus(models.TextChoices):
    PROPOSED = 'proposed', 'Zaproponowane'
    ACCEPTED = 'accepted', 'Przyjęte'
    DECLINED = 'declined', 'Odrzucone'
    EXPIRED = 'expired', 'Bez odpowiedzi'
    CANCELLED = 'cancelled', 'Wycofane'


class Assignment(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='assignments')
    team = models.ForeignKey('teams.Team', null=True, blank=True, on_delete=models.SET_NULL, related_name='assignments')
    animator = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='assignments',
    )  # null = przydział na cały zespół, bez wskazania osoby
    is_support = models.BooleanField('wsparcie', default=False)  # "Delfinki · wsparcie" — nie liczy się do obsady
    status = models.CharField(max_length=12, choices=AssignmentStatus.choices, default=AssignmentStatus.PROPOSED)
    fee = models.DecimalField('stawka', max_digits=8, decimal_places=2, null=True, blank=True)
    # Denormalizacja start/end z Event — wymagana przez ExclusionConstraint
    # poniżej (Postgres nie umie wyrazić ograniczenia GiST przez FK do innej
    # tabeli). Utrzymywana przez save() niżej, nigdy nie ustawiana ręcznie.
    start = models.DateTimeField(editable=False)
    end = models.DateTimeField(editable=False)
    proposed_at = models.DateTimeField(auto_now_add=True)
    respond_by = models.DateTimeField('termin odpowiedzi')
    responded_at = models.DateTimeField(null=True, blank=True)
    reminders_sent = models.PositiveSmallIntegerField(default=0)
    proposed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='proposals',
    )

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'przydział'
        verbose_name_plural = 'przydziały'
        ordering = ['-proposed_at']
        constraints = [
            # R4 — twarda gwarancja: animator nie może mieć dwóch przyjętych
            # przydziałów, których terminy się nakładają. Wymaga rozszerzenia
            # `btree_gist` (migracja 0002, BtreeGistExtension).
            ExclusionConstraint(
                name='brak_nakladajacych_sie_przydzialow_animatora',
                expressions=[
                    (TsTzRange('start', 'end', RangeBoundary()), RangeOperators.OVERLAPS),
                    ('animator', RangeOperators.EQUAL),
                ],
                condition=models.Q(status=AssignmentStatus.ACCEPTED, animator__isnull=False),
            ),
        ]

    def __str__(self):
        who = self.animator or self.team or '—'
        return f'{self.event} — {who} ({self.get_status_display()})'

    def okno_meldunku(self, teraz=None):
        """Meldunek możliwy od MELDUNEK_PRZED_MIN przed startem do końca wydarzenia, tylko z przyjętego przydziału."""
        teraz = teraz or timezone.now()
        od = self.event.start - timedelta(minutes=settings.MELDUNEK_PRZED_MIN)
        return self.status == AssignmentStatus.ACCEPTED and od <= teraz <= self.event.end

    def obecnosc(self):
        """[(osoba, czas meldunku albo None)]: osoba z przydziału albo aktywni członkowie zespołu.
        Stary meldunek bez osoby (animator=None) liczy się tylko przy przydziale osobistym."""
        meldunki = {c.animator_id: c.at for c in self.checkins.all()}
        if self.animator_id:
            return [(self.animator, meldunki.get(self.animator_id) or meldunki.get(None))]
        osoby = [m.animator for m in self.team.memberships.all() if m.left_at is None] if self.team else []
        return [(u, meldunki.get(u.pk)) for u in osoby]

    def meldunek_dla(self, user):
        return dict((u.pk, at) for u, at in self.obecnosc()).get(user.pk)

    def save(self, *args, **kwargs):
        self.start = self.event.start
        self.end = self.event.end
        super().save(*args, **kwargs)


class CheckIn(models.Model):
    """Meldunek jednej osoby na miejscu. animator=None tylko w starych rekordach (sprzed 2026-11-30), gdy meldunek
    wisiał na przydziale bez wskazania osoby — przy przydziale osobistym to ta osoba, przy zespołowym nie wiadomo kto."""
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name='checkins')
    animator = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name='checkins', verbose_name='kto')
    at = models.DateTimeField(auto_now_add=True)
    lat = models.FloatField(null=True, blank=True)
    lng = models.FloatField(null=True, blank=True)

    class Meta:
        verbose_name = 'check-in'
        verbose_name_plural = 'check-iny'
        ordering = ['-at']
        constraints = [models.UniqueConstraint(fields=['assignment', 'animator'], name='meldunek_raz_na_osobe')]

    def __str__(self):
        return f'{self.assignment} — {self.at:%H:%M}'


class EventReport(models.Model):
    event = models.OneToOneField(Event, on_delete=models.CASCADE, related_name='report')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    due_at = models.DateTimeField()  # event.end + 24h
    submitted_at = models.DateTimeField(null=True, blank=True)
    kids_actual = models.PositiveSmallIntegerField('liczba dzieci (faktyczna)', null=True, blank=True)
    went_well = models.TextField('co poszło dobrze', blank=True)
    issues = models.TextField('problemy', blank=True)
    client_mood = models.PositiveSmallIntegerField('nastrój klienta (1-5)', null=True, blank=True)
    equipment_returned = models.BooleanField('sprzęt zwrócony', default=False)
    extra_hours = models.DecimalField('nadgodziny', max_digits=4, decimal_places=2, default=0)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'raport z wydarzenia'
        verbose_name_plural = 'raporty z wydarzeń'

    def __str__(self):
        return f'Raport — {self.event}'


class Equipment(models.Model):
    name = models.CharField('nazwa', max_length=80)
    total_qty = models.PositiveSmallIntegerField('ilość łącznie', default=1)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'sprzęt'
        verbose_name_plural = 'sprzęt'
        ordering = ['name']

    def __str__(self):
        return self.name


class EquipmentBooking(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='equipment')
    equipment = models.ForeignKey(Equipment, on_delete=models.PROTECT, related_name='bookings')
    qty = models.PositiveSmallIntegerField(default=1)
    checked_out_at = models.DateTimeField(null=True, blank=True)
    checked_in_at = models.DateTimeField(null=True, blank=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'rezerwacja sprzętu'
        verbose_name_plural = 'rezerwacje sprzętu'

    def __str__(self):
        return f'{self.equipment} × {self.qty} — {self.event}'
