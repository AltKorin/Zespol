from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords


class Skill(models.Model):
    name = models.CharField('nazwa', max_length=60, unique=True)  # "malowanie twarzy", "dmuchańce", "scena"

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'umiejętność'
        verbose_name_plural = 'umiejętności'
        ordering = ['name']

    def __str__(self):
        return self.name


class Team(models.Model):
    name = models.CharField('nazwa', max_length=60, unique=True)  # "Biedronki"
    slug = models.SlugField(unique=True)
    color = models.CharField('kolor bazowy', max_length=7)        # #C7452F
    color_tint = models.CharField('kolor tła (tint)', max_length=7)   # #FBEDEA
    color_text = models.CharField('kolor tekstu', max_length=7)       # #C7452F
    lead = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='led_teams',
    )
    base_city = models.CharField('miasto bazowe', max_length=60, blank=True)
    skills = models.ManyToManyField(Skill, blank=True, related_name='teams')
    is_active = models.BooleanField('aktywny', default=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'zespół'
        verbose_name_plural = 'zespoły'
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def members(self):
        return self.memberships.filter(left_at__isnull=True)

    def utilization(self, day):
        """Suma godzin przyjętych zleceń tego dnia / dostępne godziny (settings.DAY_START_HOUR..DAY_END_HOUR)."""
        from django.conf import settings as dj_settings

        from apps.events.models import Assignment, AssignmentStatus

        window_hours = dj_settings.DAY_END_HOUR - dj_settings.DAY_START_HOUR
        assignments = Assignment.objects.filter(
            team=self, status=AssignmentStatus.ACCEPTED, event__start__date=day,
        ).select_related('event')
        booked_hours = sum(
            (a.event.end - a.event.start).total_seconds() / 3600 for a in assignments
        )
        return min(booked_hours / window_hours, 1.0) if window_hours else 0.0

    def confirmation_rate(self, since=None):
        """Udział przydziałów odpowiedzianych na czas (ACCEPTED/DECLINED, nie EXPIRED)."""
        from apps.events.models import Assignment, AssignmentStatus

        qs = Assignment.objects.filter(team=self)
        if since:
            qs = qs.filter(proposed_at__gte=since)
        qs = qs.exclude(status=AssignmentStatus.PROPOSED)
        total = qs.count()
        if not total:
            return None
        on_time = qs.exclude(status=AssignmentStatus.EXPIRED).count()
        return round(on_time / total * 100)

    def report_on_time_rate(self, since=None):
        """Udział raportów złożonych przed `due_at`."""
        from apps.events.models import EventReport

        qs = EventReport.objects.filter(event__assignments__team=self, submitted_at__isnull=False).distinct()
        if since:
            qs = qs.filter(event__start__gte=since)
        total = qs.count()
        if not total:
            return None
        on_time = qs.filter(submitted_at__lte=models.F('due_at')).count()
        return round(on_time / total * 100)


class TeamMembership(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='memberships')
    animator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='memberships')
    is_lead = models.BooleanField('lider', default=False)
    joined_at = models.DateField('dołączył(a)')
    left_at = models.DateField('odszedł(a)', null=True, blank=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'członkostwo zespołu'
        verbose_name_plural = 'członkostwa zespołów'
        constraints = [
            models.UniqueConstraint(
                fields=['team', 'animator'], condition=models.Q(left_at__isnull=True),
                name='unikalne_aktywne_czlonkostwo',
            ),
        ]

    def __str__(self):
        return f'{self.animator} — {self.team}'


class Availability(models.Model):
    OFF = 'off'
    PARTIAL = 'partial'
    KIND_CHOICES = [(OFF, 'Niedostępny'), (PARTIAL, 'Częściowo')]

    animator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='availability')
    start = models.DateTimeField('od')
    end = models.DateTimeField('do')
    kind = models.CharField(max_length=12, choices=KIND_CHOICES, default=OFF)
    reason = models.CharField('powód', max_length=140, blank=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'niedostępność'
        verbose_name_plural = 'niedostępności'
        constraints = [
            models.CheckConstraint(condition=models.Q(end__gt=models.F('start')), name='dostepnosc_koniec_po_starcie'),
        ]
        ordering = ['start']

    def __str__(self):
        return f'{self.animator} — {self.get_kind_display()} ({self.start:%d.%m %H:%M}–{self.end:%H:%M})'
