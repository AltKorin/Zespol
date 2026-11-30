from django import forms
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils.text import slugify

from apps.accounts.models import AnimatorProfile, Role, User
from apps.billing.models import Invoice, InvoiceStatus, Payout
from apps.events.models import Equipment, Event
from apps.organizers.models import Organizer, OrganizerStatus, OsobaOrganizatora
from apps.teams.models import Skill, Team, TeamMembership


class OrganizerForm(forms.ModelForm):
    class Meta:
        model = Organizer
        fields = ['name', 'type', 'status', 'contact_person', 'email', 'phone', 'tax_id', 'address', 'city',
                  'discount_pct', 'notes']
        widgets = {'phone': forms.TextInput(attrs={'type': 'tel'})}


class OsobaKlientaForm(forms.ModelForm):
    class Meta:
        model = OsobaOrganizatora
        fields = ['organizer', 'imie', 'email', 'funkcja', 'powiadomienia']
        widgets = {'email': forms.EmailInput(attrs={'autocomplete': 'off', 'autocapitalize': 'none', 'spellcheck': 'false'})}

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields['organizer'].queryset = Organizer.objects.exclude(status=OrganizerStatus.DORMANT).order_by('name')
        self.fields['organizer'].label = 'klient (hotel, ośrodek)'


def _jasniej(hex_kolor, ile=0.88):
    """Kolor tła etykiety zespołu: bazowy zmieszany z bielą."""
    r, g, b = (int(hex_kolor[i:i + 2], 16) for i in (1, 3, 5))
    return '#' + ''.join(f'{round(c + (255 - c) * ile):02X}' for c in (r, g, b))


class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ['name', 'color', 'base_city', 'lead', 'skills', 'is_active']
        widgets = {'color': forms.TextInput(attrs={'type': 'color'})}
        labels = {'color': 'kolor zespołu'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['lead'].queryset = User.objects.filter(role=Role.ANIMATOR, is_active=True).order_by('display_name')
        self.fields['lead'].label = 'lider'
        self.fields['skills'].required = False
        if not self.instance.pk:
            self.initial.setdefault('color', '#17635F')

    def clean_color(self):
        c = self.cleaned_data['color']
        if len(c) != 7 or not c.startswith('#') or any(ch not in '0123456789abcdefABCDEF' for ch in c[1:]):
            raise forms.ValidationError('Wybierz kolor z palety.')
        return c.upper()

    def save(self, commit=True):
        t = super().save(commit=False)
        t.color_tint, t.color_text = _jasniej(t.color), t.color
        if not t.slug:
            baza = slugify(t.name) or 'zespol'
            t.slug, n = baza, 2
            while Team.objects.filter(slug=t.slug).exclude(pk=t.pk).exists():
                t.slug, n = f'{baza}-{n}', n + 1
        if commit:
            t.save()
            self.save_m2m()
        return t


class OsobaForm(forms.ModelForm):
    """Osoba (animator / kelner… albo koordynator): konto + profil + zespoły w jednym formularzu.
    Tylko właściciel nadaje rolę właściciela i zmienia konta właścicieli."""
    potrzebuje_uzytkownika = True
    password = forms.CharField(label='hasło', required=False, widget=forms.PasswordInput,
                               help_text='Przy zmianie zostaw puste, żeby nie zmieniać hasła.')
    city = forms.CharField(label='miasto', required=False, max_length=60)
    default_fee = forms.DecimalField(label='stawka za zlecenie (zł)', required=False, min_value=0, max_digits=8, decimal_places=2)
    started_at = forms.DateField(label='współpraca od', required=False)
    skills = forms.ModelMultipleChoiceField(label='umiejętności', queryset=Skill.objects.all(), required=False)
    teams = forms.ModelMultipleChoiceField(label='zespoły', queryset=Team.objects.filter(is_active=True), required=False)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'display_name', 'username', 'email', 'phone', 'role', 'is_active']
        widgets = {'phone': forms.TextInput(attrs={'type': 'tel'})}
        labels = {'username': 'login', 'is_active': 'konto aktywne', 'role': 'rola'}
        help_texts = {'username': 'Do logowania w telefonie, bez spacji.',
                      'is_active': 'Wyłączone konto nie zaloguje się; historia zleceń zostaje.'}

    def __init__(self, *args, uzytkownik=None, **kwargs):
        super().__init__(*args, **kwargs)
        u = self.instance
        role = [(Role.ANIMATOR, 'Wykonawca (telefon)'), (Role.COORDINATOR, 'Koordynator (panel)')]
        if uzytkownik is not None and uzytkownik.role == Role.OWNER:
            role.append((Role.OWNER, 'Właściciel'))
        self.fields['role'].choices = role
        self.fields['role'].required = False  # puste = wykonawca (albo bez zmian przy edycji)
        self.initial.setdefault('role', Role.ANIMATOR)
        if u.pk:
            p = getattr(u, 'animator', None)
            if p:
                self.initial.update(city=p.city, default_fee=p.default_fee, started_at=p.started_at,
                                    skills=list(p.skills.all()))
            self.initial['teams'] = [m.team for m in u.memberships.filter(left_at__isnull=True)]
        else:
            self.fields['password'].required = True
            self.fields['password'].help_text = 'Hasło startowe — przekaż je osobie, zmieni je po zalogowaniu.'

    def clean_password(self):
        p = self.cleaned_data.get('password')
        if p:
            validate_password(p, self.instance)
        return p

    @transaction.atomic
    def save(self, commit=True):
        from django.utils import timezone
        u = super().save(commit=False)
        if not u.role:
            u.role = self.initial.get('role') if self.instance.pk else Role.ANIMATOR
        if self.cleaned_data.get('password'):
            u.set_password(self.cleaned_data['password'])
        u.save()
        p, _ = AnimatorProfile.objects.get_or_create(user=u)
        p.city = self.cleaned_data.get('city') or ''
        p.default_fee = self.cleaned_data.get('default_fee') or 0
        p.started_at = self.cleaned_data.get('started_at')
        p.save()
        p.skills.set(self.cleaned_data.get('skills') or [])
        chce = set(self.cleaned_data.get('teams') or [])
        aktywne = {m.team: m for m in u.memberships.filter(left_at__isnull=True)}
        dzis = timezone.localdate()
        for team, m in aktywne.items():
            if team not in chce:
                m.left_at = dzis
                m.save(update_fields=['left_at'])
        for team in chce - aktywne.keys():
            TeamMembership.objects.create(team=team, animator=u, joined_at=dzis)
        return u


class SkillForm(forms.ModelForm):
    class Meta:
        model = Skill
        fields = ['name']


class EquipmentForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = ['name', 'total_qty']


class FakturaForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = ['organizer', 'events', 'number', 'amount_net', 'vat_rate', 'issue_date', 'due_date']
        labels = {'organizer': 'organizator', 'events': 'wydarzenia'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['events'].queryset = Event.objects.order_by('-start')
        self.fields['events'].required = False
        self.fields['number'].required = False

    def clean_amount_net(self):
        k = self.cleaned_data['amount_net']
        if k is None or k < 0:
            raise forms.ValidationError('Kwota nie może być ujemna.')
        return k

    def clean(self):
        d = super().clean()
        if d.get('issue_date') and d.get('due_date') and d['due_date'] < d['issue_date']:
            self.add_error('due_date', 'Termin płatności nie może być przed datą wystawienia.')
        return d

    def save(self, commit=True):
        f = super().save(commit=False)
        if not f.pk:
            f.status = InvoiceStatus.TO_ISSUE
        f.number = f.number or None  # puste = bez numeru (unikalność dotyczy tylko nadanych numerów)
        if commit:
            f.save()
            self.save_m2m()
        return f


class WyplataForm(forms.ModelForm):
    class Meta:
        model = Payout
        fields = ['period_month', 'team', 'animator', 'amount']
        labels = {'period_month': 'miesiąc (dowolny dzień)', 'team': 'zespół', 'animator': 'osoba'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['animator'].queryset = User.objects.filter(role=Role.ANIMATOR).order_by('display_name')

    def clean(self):
        d = super().clean()
        if bool(d.get('team')) == bool(d.get('animator')):
            raise forms.ValidationError('Wybierz zespół albo osobę (jedno z dwóch).')
        if d.get('amount') is not None and d['amount'] < 0:
            self.add_error('amount', 'Kwota nie może być ujemna.')
        if d.get('period_month'):
            d['period_month'] = d['period_month'].replace(day=1)
        return d

    def save(self, commit=True):
        p = super().save(commit=False)
        p.period_month = self.cleaned_data['period_month']
        if commit:
            p.save()
        return p
