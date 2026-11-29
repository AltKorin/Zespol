"""Przypomnienie o płatności: no-reply + Reply-To; bez e-maila organizatora nic nie wychodzi i nic się nie liczy."""
from datetime import timedelta

from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.billing.models import Invoice, InvoiceStatus
from apps.billing.services import send_invoice_reminder
from apps.organizers.models import Organizer


@override_settings(KONTAKT_EMAIL='biuro@example.pl', DEFAULT_FROM_EMAIL='Animatorzy <no-reply@sudomie.pl>')
class Przypomnienia(TestCase):
    def faktura(self, email):
        org = Organizer.objects.create(name='Hotel', email=email)
        return Invoice.objects.create(organizer=org, amount_net=500, status=InvoiceStatus.ISSUED, number='FV/1',
                                      due_date=timezone.localdate() - timedelta(days=5))

    def test_mail_z_reply_to(self):
        f = self.faktura('hotel@example.pl')
        self.assertTrue(send_invoice_reminder(f))
        m = mail.outbox[0]
        self.assertEqual((m.from_email, m.to, m.reply_to), ('Animatorzy <no-reply@sudomie.pl>', ['hotel@example.pl'], ['biuro@example.pl']))
        self.assertEqual(Invoice.objects.get(pk=f.pk).reminders_sent, 1)

    def test_bez_emaila_nic_nie_wychodzi(self):
        f = self.faktura('')
        self.assertFalse(send_invoice_reminder(f))
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(Invoice.objects.get(pk=f.pk).reminders_sent, 0)
