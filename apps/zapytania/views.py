from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from inertia import render

from apps.ops.decorators import staff_required
from apps.panel.views import _usun

from .models import StatusZapytania, Zapytanie
from .services import zamien_na_organizatora


@staff_required
def lista(request):
    widok = request.GET.get('widok', 'otwarte')
    qs = Zapytanie.objects.select_related('organizator', 'wydarzenie')
    qs = qs.filter(status__in=[StatusZapytania.NOWE, StatusZapytania.W_TOKU]) if widok == 'otwarte' else qs.exclude(
        status__in=[StatusZapytania.NOWE, StatusZapytania.W_TOKU])
    return render(request, 'Zapytania', {'widok': widok, 'zapytania': [{
        'id': z.pk, 'kiedy': timezone.localtime(z.utworzono).isoformat(), 'zrodlo': z.zrodlo, 'imie': z.imie, 'email': z.email,
        'telefon': z.telefon, 'obiekt': z.obiekt, 'miejscowosc': z.miejscowosc, 'termin': z.termin.isoformat() if z.termin else None,
        'uczestnicy': z.uczestnicy, 'atrakcje': z.atrakcje, 'wiadomosc': z.wiadomosc, 'status': z.status,
        'status_nazwa': z.get_status_display(), 'wydarzenie_id': z.wydarzenie_id,
        'organizator': str(z.organizator) if z.organizator else None,
    } for z in qs[:200]]})


@staff_required
def akcja(request, pk, akcja):
    if request.method != 'POST':
        raise Http404
    z = get_object_or_404(Zapytanie, pk=pk)
    if akcja == 'wydarzenie':
        zamien_na_organizatora(z)
        return redirect(f'/wydarzenia/nowe/?zapytanie={z.pk}')
    if akcja == 'w-toku':
        z.status = StatusZapytania.W_TOKU
    elif akcja == 'odrzuc':
        z.status = StatusZapytania.ODRZUCONE
    elif akcja == 'przywroc':
        z.status = StatusZapytania.NOWE
    else:
        raise Http404
    z.save(update_fields=['status'])
    messages.success(request, f'{z}: {z.get_status_display().lower()}.')
    return redirect('/zapytania/')


@staff_required
def usun(request, pk):
    return _usun(request, get_object_or_404(Zapytanie, pk=pk), '/zapytania/')
