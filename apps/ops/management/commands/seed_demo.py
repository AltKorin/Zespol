"""Dane demo — fikcyjne osoby, firmy i kwoty (patrz design_handoff/README.md:
„Dane w makietach są przykładowe... nie przenoś ich do fixtures inaczej niż
jako dane demo" — to jest właśnie to). Idempotentne: `--flush` czyści dane
domenowe (nie ruszą superusera) przed ponownym zasianiem."""
import random
from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify

from apps.accounts.models import AnimatorProfile, Role, User
from apps.billing.models import Invoice, InvoiceStatus, Payout
from apps.comms.models import ActivityLog
from apps.events import services as event_services
from apps.events.models import Assignment, AssignmentStatus, Event, EventReport
from apps.organizers.models import Organizer, OrganizerStatus, OrganizerType
from apps.teams.models import Skill, Team, TeamMembership
from config.branza import biezaca, rodzaje_choices

TEAMS = [
    ('Biedronki', '#C7452F', '#FBEDEA', '#C7452F', 'Kartuzy'),
    ('Iskierki', '#E4842E', '#FBF0E3', '#B0651C', 'Kościerzyna'),
    ('Motylki', '#A03B8F', '#F7EAF5', '#8E2F80', 'Chmielno'),
    ('Delfinki', '#2E7D96', '#E7F1F4', '#1F6478', 'Gdynia'),
    ('Wesołki', '#2D6A4F', '#EAF3EE', '#2D6A4F', 'Sierakowice'),
]
FIRST_NAMES = ['Kasia', 'Ania', 'Magda', 'Ola', 'Zosia', 'Marta', 'Ewa', 'Nina', 'Tomek', 'Piotr',
               'Krzysiek', 'Michał', 'Weronika', 'Julia', 'Dominika', 'Basia', 'Karolina', 'Adam', 'Paweł']
LAST_INITIALS = list('WKMLPRTSNBGJDZCF')
ORGANIZERS = [
    ('Hotel Mera', OrganizerType.HOTEL, 'Gdynia'), ('Przedszkole Słoneczko', OrganizerType.SCHOOL, 'Kartuzy'),
    ('Firma Baltic Software', OrganizerType.COMPANY, 'Gdańsk'), ('Anna Nowak', OrganizerType.PRIVATE, 'Kościerzyna'),
    ('Urząd Gminy Chmielno', OrganizerType.INSTITUTION, 'Chmielno'), ('Restauracja Kaszubska Chata', OrganizerType.COMPANY, 'Sierakowice'),
    ('Szkoła Podstawowa nr 3', OrganizerType.SCHOOL, 'Bytów'), ('Marek Kowalski', OrganizerType.PRIVATE, 'Gdańsk'),
    ('Hotel Solny', OrganizerType.HOTEL, 'Sopot'), ('Przedszkole Bajka', OrganizerType.SCHOOL, 'Kartuzy'),
    ('Firma Nordic Fish', OrganizerType.COMPANY, 'Gdynia'), ('Justyna Lewandowska', OrganizerType.PRIVATE, 'Kartuzy'),
    ('Biblioteka Powiatowa', OrganizerType.INSTITUTION, 'Kościerzyna'), ('Hotel Kaszubski Dwór', OrganizerType.HOTEL, 'Chmielno'),
]
KIDS_EVENT_TITLES = [
    'Urodziny {n} · {k} lat', 'Piknik rodzinny — {o}', 'Festyn parafialny', 'Dzień Dziecka — {o}',
    'Warsztaty kreatywne — {o}', 'Wesele — animacje dla dzieci', 'Choinka noworoczna — {o}',
]


class Command(BaseCommand):
    help = 'Zasiewa dane demo: zespoły, animatorów, organizatorów, wydarzenia, przydziały, faktury, wypłaty.'

    def add_arguments(self, parser):
        parser.add_argument('--flush', action='store_true', help='Usuń istniejące dane domenowe przed zasianiem.')

    def handle(self, *args, **options):
        random.seed(42)
        if options['flush']:
            self._flush()

        skills = [Skill.objects.get_or_create(name=n)[0] for n in biezaca()['umiejetnosci']]
        teams = self._make_teams(skills)
        animators = self._make_animators(teams, skills)
        coordinator = self._make_coordinator()
        organizers = self._make_organizers()
        events = self._make_events(organizers, skills)
        self._make_assignments(events, teams, animators)
        self._make_reports_and_invoices(events)
        self._make_payouts()
        self._make_activity(coordinator)
        self._make_extras(events)
        self._make_portal(organizers, coordinator)

        self.stdout.write(self.style.SUCCESS(
            f'Zasiano: {len(teams)} zespołów, {len(animators)} animatorów, '
            f'{len(organizers)} organizatorów, {len(events)} wydarzeń.'
        ))

    def _make_extras(self, events):
        """Sprzęt i przykładowe zapytania ze strony — żeby te ekrany w demo nie były puste."""
        from apps.events.models import Equipment, EquipmentBooking
        from apps.zapytania.models import Zapytanie
        sprzet = [Equipment.objects.create(name=n, total_qty=q) for n, q in
                  [('Łuki do archery tag', 12), ('Maski ochronne', 12), ('Farby do twarzy', 6), ('Nagłośnienie', 2)]]
        for e in events[:6]:
            EquipmentBooking.objects.create(event=e, equipment=random.choice(sprzet), qty=random.randint(1, 4))
        dzis = timezone.localdate()
        Zapytanie.objects.create(klucz='demo-1', zrodlo='zapytanie-animacje', imie='Agnieszka Wrona',
                                 email='recepcja@hotel-przyklad.pl', telefon='600 100 200', obiekt='Hotel Nad Jeziorem',
                                 miejscowosc='Chmielno', termin=dzis + timedelta(days=24), uczestnicy=35,
                                 atrakcje=['Animacje dla dzieci', 'Ognisko i wieczór tematyczny'],
                                 wiadomosc='Grupa rodzinna na weekend, dzieci 4–10 lat.')
        Zapytanie.objects.create(klucz='demo-2', zrodlo='zapytanie-animacje', imie='Tomasz Lis', email='tomasz@firma-przyklad.pl',
                                 obiekt='Firma Przykład', miejscowosc='Gdańsk', termin=dzis + timedelta(days=40), uczestnicy=60,
                                 atrakcje=['Archery tag dla dorosłych'], wiadomosc='Integracja firmowa, popołudnie.')

    def _flush(self):
        from apps.events.models import Equipment
        from apps.zapytania.models import Zapytanie
        for model in [ActivityLog, Zapytanie, Payout, Invoice, EventReport, Assignment, Event, Equipment, Organizer,
                      TeamMembership, Team, Skill, AnimatorProfile]:
            model.objects.all().delete()
        User.objects.exclude(is_superuser=True).delete()

    def _make_teams(self, skills):
        teams = []
        for name, color, tint, text, city in TEAMS:
            team, _ = Team.objects.get_or_create(name=name, defaults={
                'slug': name.lower().replace('ł', 'l').replace('ś', 's').replace('ó', 'o'),
                'color': color, 'color_tint': tint, 'color_text': text, 'base_city': city,
            })
            team.skills.set(random.sample(skills, k=3))
            teams.append(team)
        return teams

    def _make_animators(self, teams, skills):
        animators = []
        idx = 0
        for team in teams:
            member_count = random.randint(3, 4)
            for i in range(member_count):
                first = FIRST_NAMES[idx % len(FIRST_NAMES)]
                initial = LAST_INITIALS[idx % len(LAST_INITIALS)]
                username = f'animator{idx + 1}'
                user, created = User.objects.get_or_create(username=username, defaults={
                    'role': Role.ANIMATOR, 'display_name': f'{first} {initial}.',
                    'first_name': first, 'phone': f'+4850010{idx:04d}',
                })
                if created:
                    user.set_password('animator12345')
                    user.save()
                profile, _ = AnimatorProfile.objects.get_or_create(user=user, defaults={
                    'started_at': timezone.localdate() - timedelta(days=random.randint(60, 1200)),
                    'default_fee': random.choice([120, 150, 180, 200]),
                    'city': team.base_city,
                    'rating_avg': round(random.uniform(4.2, 5.0), 1),
                })
                profile.skills.set(random.sample(skills, k=2))
                TeamMembership.objects.get_or_create(
                    team=team, animator=user, defaults={
                        'is_lead': i == 0, 'joined_at': profile.started_at,
                    },
                )
                if i == 0:
                    team.lead = user
                    team.save(update_fields=['lead'])
                animators.append(user)
                idx += 1
        return animators

    def _make_coordinator(self):
        user, created = User.objects.get_or_create(username='koordynator', defaults={
            'role': Role.COORDINATOR, 'display_name': 'Beata Koordynator',
        })
        if created:
            user.set_password('koordynator12345')
            user.save()
        return user

    def _make_organizers(self):
        organizers = []
        for name, otype, city in ORGANIZERS:
            status = random.choice(list(OrganizerStatus)[:3] + [OrganizerStatus.DORMANT])
            organizer, _ = Organizer.objects.get_or_create(name=name, defaults={
                'type': otype, 'status': status, 'city': city,
                'phone': f'+4860{random.randint(1000000, 9999999)}',
                'email': f'kontakt@{name.lower().split()[0]}.example.pl',
                'tax_id': f'{random.randint(1000000000, 9999999999)}',
                'notes': 'Preferuje kontakt telefoniczny, nie mailowy.' if random.random() < 0.4 else '',
            })
            organizers.append(organizer)
        return organizers

    def _make_portal(self, organizers, coordinator):
        """Osoby hoteli z dostępem do portalu + rozmowa przy najbliższym wydarzeniu (demo portalu klienta)."""
        from apps.comms.models import Message, MessageAudience
        from apps.organizers.models import OsobaOrganizatora
        for o in organizers:
            if o.type != OrganizerType.HOTEL:
                continue
            domena = slugify(o.name.replace('Hotel ', '')) + '.example.pl'
            recepcja, _ = OsobaOrganizatora.objects.get_or_create(organizer=o, email=f'recepcja@{domena}', defaults={
                'imie': f'{random.choice(FIRST_NAMES)} {random.choice(LAST_INITIALS)}.', 'funkcja': 'recepcja'})
            OsobaOrganizatora.objects.get_or_create(organizer=o, email=f'kierownik@{domena}', defaults={
                'imie': f'{random.choice(FIRST_NAMES)} {random.choice(LAST_INITIALS)}.', 'funkcja': 'kierownik',
                'powiadomienia': False})
            e = o.events.filter(start__gte=timezone.now()).exclude(status='cancelled').order_by('start').first()
            if e and not e.messages.filter(audience=MessageAudience.ALL).exists():
                Message.objects.create(event=e, author=coordinator, audience=MessageAudience.ALL,
                                       body='Dzień dobry, potwierdzamy termin. Czy sala będzie wolna od 30 minut przed startem?')
                Message.objects.create(event=e, portal_author=recepcja, audience=MessageAudience.ALL,
                                       body='Tak, sala konferencyjna na parterze, klucz w recepcji.')

    def _make_events(self, organizers, skills):
        events = []
        now = timezone.now()
        now - timedelta(days=10)
        for i in range(28):
            day_offset = random.randint(-10, 18)
            day = (now + timedelta(days=day_offset)).date()
            hour = random.choice([10, 11, 13, 14, 16, 17, 18])
            start = timezone.make_aware(datetime.combine(day, time(hour, 0)))
            duration_hours = random.choice([2, 3, 3, 4])
            end = start + timedelta(hours=duration_hours)
            organizer = random.choice(organizers)
            kind = random.choice(rodzaje_choices())[0]
            title_tpl = random.choice(KIDS_EVENT_TITLES)
            title = title_tpl.format(
                n=random.choice(['Zosi', 'Kuby', 'Ani', 'Mai', 'Antka']), k=random.randint(3, 10), o=organizer.name,
            )
            event = Event.objects.create(
                title=title, kind=kind, organizer=organizer, start=start, end=end,
                venue_name=organizer.name if organizer.type in (OrganizerType.HOTEL, OrganizerType.SCHOOL) else '',
                city=organizer.city, kids_count=random.randint(8, 40),
                required_animators=random.choice([1, 2, 2, 3]),
                price_net=random.choice([400, 600, 800, 1200, 1800]),
                organizer_note='Dwoje dzieci z alergią pokarmową — bez orzechów.' if random.random() < 0.2 else '',
            )
            if random.random() < 0.5:
                event.required_skills.set(random.sample(skills, k=1))
            events.append(event)
        return events

    def _make_assignments(self, events, teams, animators):
        now = timezone.now()
        for event in events:
            team = random.choice(teams)
            roll = random.random()
            if event.start < now - timedelta(hours=2):
                status = AssignmentStatus.ACCEPTED
            elif roll < 0.15:
                continue  # zostaw nieobsadzone
            elif roll < 0.35:
                status = AssignmentStatus.PROPOSED
            else:
                status = AssignmentStatus.ACCEPTED

            proposed_at = event.start - timedelta(days=random.randint(2, 10))
            respond_by = event_services.calculate_respond_by(event.start, proposed_at)
            assignment = Assignment(
                event=event, team=team, status=status,
                fee=random.choice([120, 150, 180]), respond_by=respond_by,
            )
            assignment.save()
            if status == AssignmentStatus.ACCEPTED:
                assignment.responded_at = proposed_at + timedelta(hours=2)
                assignment.save(update_fields=['responded_at'])
                if event.end < now:  # meldunek każdej osoby z zespołu
                    for m in team.memberships.filter(left_at__isnull=True):
                        assignment.checkins.create(animator=m.animator)
            event_services.recompute_status(event)

    def _make_reports_and_invoices(self, events):
        timezone.now()
        for event in events:
            event.refresh_from_db()
            if event.status not in ('done', 'settled'):
                continue
            due_at = event.end + timedelta(hours=24)
            submitted = random.random() < 0.7
            EventReport.objects.create(
                event=event, due_at=due_at,
                submitted_at=due_at - timedelta(hours=3) if submitted else None,
                kids_actual=event.kids_count, went_well='Dzieci bawiły się świetnie, animacja przedłużona.' if submitted else '',
                client_mood=random.randint(4, 5) if submitted else None,
                equipment_returned=submitted,
            )
            invoice = Invoice.objects.create(
                organizer=event.organizer, amount_net=event.price_net or 0,
                status=InvoiceStatus.WAITING_REPORT,
            )
            invoice.events.add(event)
            if submitted:
                invoice.status = InvoiceStatus.TO_ISSUE
                if random.random() < 0.7:
                    invoice.status = InvoiceStatus.ISSUED
                    invoice.issue_date = due_at.date()
                    invoice.number = f'FV/{invoice.issue_date:%Y}/{invoice.pk:03d}'
                    invoice.due_date = invoice.issue_date + timedelta(days=14)
                    if invoice.due_date < timezone.localdate() and random.random() < 0.5:
                        pass  # zostaje ISSUED i po terminie — to jest scenariusz demo
                    elif random.random() < 0.5:
                        invoice.status = InvoiceStatus.PAID
                        invoice.paid_at = invoice.due_date
                invoice.save()
            event_services.recompute_status(event)

    def _make_payouts(self):
        from apps.billing.services import generate_monthly_payouts

        generate_monthly_payouts(timezone.localdate())

    def _make_activity(self, actor):
        verbs = ['confirmed', 'checked_in', 'note_added', 'reminded']
        for event in Event.objects.order_by('-start')[:10]:
            ActivityLog.objects.create(
                actor=actor, verb=random.choice(verbs), event=event, target_repr=str(event),
            )
