from django import forms

from config.branza import rodzaje_choices

from .models import Event, EventReport


class EventForm(forms.ModelForm):
    kind = forms.ChoiceField(label='Rodzaj', choices=rodzaje_choices)  # słownik branży, nie stała w kodzie

    class Meta:
        model = Event
        fields = [
            'title', 'kind', 'organizer', 'start', 'end', 'venue_name', 'address', 'city',
            'kids_count', 'required_animators', 'required_skills', 'price_net',
            'organizer_note', 'internal_note',
        ]
        widgets = {
            'start': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'end': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


class EventReportForm(forms.ModelForm):
    class Meta:
        model = EventReport
        fields = ['kids_actual', 'went_well', 'issues', 'client_mood', 'equipment_returned', 'extra_hours']
