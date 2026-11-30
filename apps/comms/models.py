from django.conf import settings
from django.db import models


class MessageAudience(models.TextChoices):
    INTERNAL = 'internal', 'Wewnętrzny'
    ALL = 'all', 'Z organizatorem'


class Message(models.Model):
    event = models.ForeignKey('events.Event', on_delete=models.CASCADE, related_name='messages')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    portal_author = models.ForeignKey('organizers.OsobaOrganizatora', null=True, blank=True, on_delete=models.SET_NULL,
                                      related_name='wiadomosci', verbose_name='autor z portalu klienta')
    body = models.TextField('treść')
    audience = models.CharField(max_length=10, choices=MessageAudience.choices, default=MessageAudience.INTERNAL)
    created_at = models.DateTimeField(auto_now_add=True)
    read_by = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='read_messages')

    class Meta:
        verbose_name = 'wiadomość'
        verbose_name_plural = 'wiadomości'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.event} — {self.kto}: {self.body[:40]}'

    @property
    def kto(self):
        """Podpis autora: konto zespołu, osoba z portalu klienta albo organizator (osoba usunięta z listy)."""
        if self.author_id:
            return str(self.author)
        if self.portal_author_id:
            return str(self.portal_author)
        return f'{self.event.organizer} (portal)' if self.audience == MessageAudience.ALL else '—'


class NotificationChannel(models.TextChoices):
    SMS = 'sms', 'SMS'
    EMAIL = 'email', 'E-mail'
    PUSH = 'push', 'Push'
    INAPP = 'inapp', 'W aplikacji'


class Notification(models.Model):
    """Dowód wysłania — na demo `channel='sms'` NIE wysyła realnego SMS-a
    (brak integracji z SMSAPI/Twilio, DJANGO_PLAN.md sekcja 9 zostawia to
    otwarte dla właściciela), ale zapis w tabeli jest identyczny jak byłby
    na produkcji: to on jest dowodem w rozmowie "nie dostałem"."""

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    event = models.ForeignKey('events.Event', null=True, blank=True, on_delete=models.SET_NULL)
    assignment = models.ForeignKey('events.Assignment', null=True, blank=True, on_delete=models.SET_NULL)
    kind = models.CharField(max_length=30)  # proposal / reminder_48h / reminder_4h / report_due / escalation
    channel = models.CharField(max_length=10, choices=NotificationChannel.choices, default=NotificationChannel.INAPP)
    sent_at = models.DateTimeField(auto_now_add=True)
    delivered = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'powiadomienie'
        verbose_name_plural = 'powiadomienia'
        ordering = ['-sent_at']

    def __str__(self):
        return f'{self.kind} → {self.recipient} ({self.channel})'


class ActivityLog(models.Model):
    """Feed „Aktywność" na Pulpicie."""

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    verb = models.CharField(max_length=40)  # confirmed / declined / checked_in / note_added / reminded
    event = models.ForeignKey('events.Event', null=True, blank=True, on_delete=models.SET_NULL)
    target_repr = models.CharField(max_length=140, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'wpis aktywności'
        verbose_name_plural = 'aktywność'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.actor} {self.verb} {self.target_repr}'
