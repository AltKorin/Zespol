from django.contrib.auth.models import AbstractUser
from django.db import models
from simple_history.models import HistoricalRecords


class Role(models.TextChoices):
    OWNER = 'owner', 'Właściciel'
    COORDINATOR = 'coordinator', 'Koordynator'
    ANIMATOR = 'animator', 'Animator'
    ORGANIZER = 'organizer', 'Organizator'  # dostęp klienta, faza 2 — patrz DJANGO_PLAN.md


class User(AbstractUser):
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.ANIMATOR)
    phone = models.CharField('telefon', max_length=20, blank=True)
    display_name = models.CharField('nazwa wyświetlana', max_length=80, blank=True)  # "Kasia W."
    initials = models.CharField('inicjały', max_length=3, blank=True)  # fallback avatara

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'użytkownik'
        verbose_name_plural = 'użytkownicy'

    def __str__(self):
        return self.display_name or self.get_full_name() or self.username

    def save(self, *args, **kwargs):
        if not self.initials:
            name = self.display_name or self.get_full_name() or self.username
            parts = name.split()
            self.initials = (''.join(p[0] for p in parts[:2])).upper() or name[:2].upper()
        super().save(*args, **kwargs)


class AnimatorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='animator')
    started_at = models.DateField('data rozpoczęcia', null=True, blank=True)
    default_fee = models.DecimalField('stawka za zlecenie', max_digits=8, decimal_places=2, default=0)
    skills = models.ManyToManyField('teams.Skill', blank=True, related_name='animators')
    rating_avg = models.DecimalField('ocena średnia', max_digits=2, decimal_places=1, null=True, blank=True)
    city = models.CharField('miasto', max_length=60, blank=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'profil animatora'
        verbose_name_plural = 'profile animatorów'

    def __str__(self):
        return str(self.user)


class LoginEvent(models.Model):
    """Niemutowalny log logowań — audyt bezpieczeństwa wymagany dla każdego
    projektu klienckiego (patrz CLAUDE.md)."""

    LOGIN = 'login'
    LOGOUT = 'logout'
    FAILED = 'failed'
    EVENT_CHOICES = [
        (LOGIN, 'Logowanie'),
        (LOGOUT, 'Wylogowanie'),
        (FAILED, 'Nieudana próba'),
    ]

    event_type = models.CharField('typ zdarzenia', max_length=10, choices=EVENT_CHOICES)
    user = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='login_events',
    )
    username_attempted = models.CharField('próba loginu', max_length=150, blank=True)
    ip_address = models.GenericIPAddressField('adres IP', null=True, blank=True)
    user_agent = models.CharField('user agent', max_length=500, blank=True)
    timestamp = models.DateTimeField('czas', auto_now_add=True)

    class Meta:
        verbose_name = 'zdarzenie logowania'
        verbose_name_plural = 'zdarzenia logowania'
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.event_type} — {self.username_attempted or self.user} — {self.timestamp:%Y-%m-%d %H:%M}'

    def save(self, *args, **kwargs):
        if self.pk:
            raise PermissionError('LoginEvent jest niemutowalny — nie można edytować.')
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError('LoginEvent nie może być usunięty.')
