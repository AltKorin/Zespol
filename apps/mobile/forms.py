from django import forms
from django.core.validators import MinValueValidator

from apps.events.models import EventReport
from apps.teams.models import Availability
from config.branza import biezaca


class DostepnoscForm(forms.ModelForm):
    class Meta:
        model = Availability
        fields = ['start', 'end', 'kind', 'reason']
        labels = {'kind': 'rodzaj'}

    def clean(self):
        d = super().clean()
        if d.get('start') and d.get('end') and d['end'] <= d['start']:
            self.add_error('end', 'Koniec musi być po początku.')
        return d


class RaportForm(forms.ModelForm):
    client_mood = forms.TypedChoiceField(label='nastrój klienta', coerce=int, required=False, empty_value=None,
                                         choices=[(i, f'{i} / 5') for i in range(5, 0, -1)])

    class Meta:
        model = EventReport
        fields = ['kids_actual', 'went_well', 'issues', 'client_mood', 'equipment_returned', 'extra_hours']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['kids_actual'].label = f'{biezaca()["uczestnicy"]} (faktycznie)'
        self.fields['extra_hours'].validators.append(MinValueValidator(0))
