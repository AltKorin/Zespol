from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.utils import timezone
from inertia import render

from apps.accounts.models import Role
from apps.panel.views import wydarzenie_wiersz

from . import queries

# ActivityLog.verb → zdanie na pulpicie (kod w bazie zostaje po angielsku)
CZYNNOSCI = {
    'confirmed': 'potwierdza', 'declined': 'odrzuca', 'checked_in': 'melduje się:',
    'note_added': 'dodaje notatkę:', 'reminded': 'przypomnienie:', 'escalated': 'eskalacja:',
}


def _zapytania():
    from apps.zapytania.models import StatusZapytania, Zapytanie
    return [{'id': z.pk, 'kto': z.obiekt or z.imie, 'termin': z.termin.isoformat() if z.termin else None,
             'atrakcje': ', '.join(z.atrakcje)} for z in Zapytanie.objects.filter(status=StatusZapytania.NOWE)[:5]]


@login_required
def dashboard(request):
    if request.user.role == Role.ANIMATOR:
        return redirect('mobile:my_shifts')
    if request.user.role not in (Role.OWNER, Role.COORDINATOR):
        return redirect('logout')

    today = timezone.localdate()
    kpi = queries.kpi_tiles(today)
    return render(request, 'Pulpit', {
        'dzis': [wydarzenie_wiersz(e) for e in queries.today_events(today)],
        'nowe_zapytania_lista': lambda: _zapytania(),
        'kpi': {**kpi,
                'next_gap': kpi['next_gap'].isoformat() if kpi['next_gap'] else None,
                'to_invoice_amount': float(kpi['to_invoice_amount'])},
        'sprawy': lambda: [{**i, 'urgency': i['urgency'].isoformat()} for i in queries.attention_items()],
        'aktywnosc': [{
            'kto': (a.actor.display_name or a.actor.username) if a.actor else '—',
            'inicjaly': a.actor.initials if a.actor else '—',
            'co': f'{CZYNNOSCI.get(a.verb, a.verb)} {a.target_repr}',
            'kiedy': a.created_at.isoformat(),
        } for a in queries.recent_activity()],
    })
