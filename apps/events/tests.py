from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.organizers.models import Organizer
from apps.teams.models import Team

from . import services
from .models import Assignment, AssignmentStatus, Event, EventStatus


class RuleTestCase(TestCase):
    """Jeden test end-to-end na regułę biznesową (R1-R8), nie per-metoda —
    patrz notatka o strategii testowej w HANDOFF.md."""

    def setUp(self):
        self.organizer = Organizer.objects.create(name='Testowy Organizator')
        self.team = Team.objects.create(name='Testowy Zespół', slug='testowy-zespol', color='#000', color_tint='#fff', color_text='#000')
        self.animator = User.objects.create_user(username='animator1', role=Role.ANIMATOR)
        self.now = timezone.now()

    def _make_event(self, start=None, required_animators=1):
        start = start or self.now + timedelta(days=2)
        return Event.objects.create(
            title='Urodziny Zosi', organizer=self.organizer, start=start, end=start + timedelta(hours=2),
            required_animators=required_animators,
        )

    def test_r1_never_confirmed_without_full_staffing(self):
        """Definition of done: wydarzenie bez pełnej obsady NIGDY nie ma statusu Potwierdzone."""
        event = self._make_event(required_animators=2)
        assignment = Assignment.objects.create(
            event=event, animator=self.animator, status=AssignmentStatus.ACCEPTED,
            respond_by=self.now + timedelta(hours=1),
        )
        services.recompute_status(event)
        event.refresh_from_db()
        self.assertNotEqual(event.status, EventStatus.CONFIRMED)
        self.assertEqual(event.status, EventStatus.UNSTAFFED)

        # Druga osoba dopełnia obsadę -> teraz może być CONFIRMED.
        animator2 = User.objects.create_user(username='animator2', role=Role.ANIMATOR)
        Assignment.objects.create(
            event=event, animator=animator2, status=AssignmentStatus.ACCEPTED,
            respond_by=self.now + timedelta(hours=1),
        )
        services.recompute_status(event)
        event.refresh_from_db()
        self.assertEqual(event.status, EventStatus.CONFIRMED)

    def test_r4_collision_cannot_be_saved(self):
        """Kolizja terminu animatora jest niemożliwa do zapisania — test na constraint w bazie."""
        start = self.now + timedelta(days=3)
        event1 = self._make_event(start=start)
        event2 = Event.objects.create(
            title='Inne wydarzenie', organizer=self.organizer,
            start=start + timedelta(minutes=30), end=start + timedelta(hours=3),
        )
        Assignment.objects.create(
            event=event1, animator=self.animator, status=AssignmentStatus.ACCEPTED,
            respond_by=self.now + timedelta(hours=1),
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Assignment.objects.create(
                    event=event2, animator=self.animator, status=AssignmentStatus.ACCEPTED,
                    respond_by=self.now + timedelta(hours=1),
                )

    def test_r4_service_validation_gives_friendly_error_before_hitting_db(self):
        start = self.now + timedelta(days=3)
        event1 = self._make_event(start=start)
        event2 = Event.objects.create(
            title='Inne wydarzenie', organizer=self.organizer,
            start=start + timedelta(minutes=30), end=start + timedelta(hours=3),
        )
        Assignment.objects.create(
            event=event1, animator=self.animator, status=AssignmentStatus.ACCEPTED,
            respond_by=self.now + timedelta(hours=1),
        )
        pending = Assignment.objects.create(
            event=event2, animator=self.animator, status=AssignmentStatus.PROPOSED,
            respond_by=self.now + timedelta(hours=1),
        )
        with self.assertRaises(ValidationError):
            services.accept_assignment(pending)

    def test_r2_respond_by_within_45_minutes_when_event_starts_soon(self):
        proposed_at = self.now
        event_start = self.now + timedelta(hours=3)
        respond_by = services.calculate_respond_by(event_start, proposed_at)
        self.assertEqual(respond_by, proposed_at + timedelta(minutes=45))

    def test_r2_respond_by_is_earlier_of_4h_before_start_or_24h_after_proposal(self):
        proposed_at = self.now
        event_start = self.now + timedelta(days=5)
        respond_by = services.calculate_respond_by(event_start, proposed_at)
        self.assertEqual(respond_by, proposed_at + timedelta(hours=24))

    def test_r5_invoice_only_moves_to_to_issue_after_report_submitted(self):
        from apps.billing import services as billing_services
        from apps.billing.models import InvoiceStatus

        event = self._make_event(start=self.now - timedelta(hours=5))
        invoice = billing_services.ensure_invoice_for_event(event)
        self.assertEqual(invoice.status, InvoiceStatus.WAITING_REPORT)

        billing_services.mark_report_submitted_effects(event)
        invoice.refresh_from_db()
        # Brak raportu jeszcze złożonego -> nic się nie zmienia.
        self.assertEqual(invoice.status, InvoiceStatus.WAITING_REPORT)

        from .models import EventReport
        EventReport.objects.create(event=event, due_at=event.end + timedelta(hours=24), submitted_at=timezone.now())
        billing_services.mark_report_submitted_effects(event)
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, InvoiceStatus.TO_ISSUE)
