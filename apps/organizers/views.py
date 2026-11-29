from django.shortcuts import get_object_or_404, render

from apps.ops.decorators import staff_required

from .models import Organizer, OrganizerType


@staff_required
def organizer_list(request):
    type_filter = request.GET.get('type', '')
    query = request.GET.get('q', '')
    organizers = Organizer.objects.all()
    if type_filter:
        organizers = organizers.filter(type=type_filter)
    if query:
        organizers = organizers.filter(name__icontains=query)

    counts = {t.value: Organizer.objects.filter(type=t.value).count() for t in OrganizerType}
    selected_id = request.GET.get('selected')
    selected = get_object_or_404(Organizer, pk=selected_id) if selected_id else organizers.first()

    return render(request, 'organizers/list.html', {
        'organizers': organizers, 'counts': counts, 'total': Organizer.objects.count(),
        'active_type': type_filter, 'query': query, 'selected': selected,
    })


@staff_required
def organizer_detail_panel(request, pk):
    """Partial dla panelu prawej kolumny — GET po kliknięciu wiersza (HTMX)."""
    organizer = get_object_or_404(Organizer, pk=pk)
    return render(request, 'organizers/_detail_panel.html', {'selected': organizer})
