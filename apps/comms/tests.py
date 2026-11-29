from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.events.models import Assignment, AssignmentStatus, Event
from apps.organizers.models import Organizer

from .models import Notification
from .services import send_reminders


class ReminderIdempotencyTestCase(TestCase):
    """R3: „Brak raportu... generuje dokładnie jedno powiadomienie" — sprawdzamy
    to samo dla przypomnień o przydziale: wywołanie dwa razy z rzędu nie duplikuje."""

    def setUp(self):
        self.animator = User.objects.create_user(username='animator1', role=Role.ANIMATOR)
        organizer = Organizer.objects.create(name='Testowy Organizator')
        now = timezone.now()
        event = Event.objects.create(
            title='Urodziny', organizer=organizer, start=now + timedelta(hours=20), end=now + timedelta(hours=22),
        )
        self.assignment = Assignment.objects.create(
            event=event, animator=self.animator, status=AssignmentStatus.PROPOSED,
            respond_by=now + timedelta(hours=10),
        )

    def test_send_reminders_is_idempotent(self):
        send_reminders()
        first_count = Notification.objects.filter(recipient=self.animator).count()
        self.assertGreaterEqual(first_count, 1)

        send_reminders()
        second_count = Notification.objects.filter(recipient=self.animator).count()
        self.assertEqual(first_count, second_count)
