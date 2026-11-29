from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from apps.ops.decorators import staff_required

from .models import Availability, Team


@staff_required
def team_list(request):
    today = timezone.localdate()
    since = timezone.now() - timezone.timedelta(days=30)
    teams = Team.objects.filter(is_active=True).prefetch_related('memberships__animator', 'skills')
    rows = [{
        'team': t,
        'utilization': round(t.utilization(today) * 100),
        'confirmation_rate': t.confirmation_rate(since),
        'report_on_time_rate': t.report_on_time_rate(since),
    } for t in teams]
    return render(request, 'teams/list.html', {'rows': rows})


@staff_required
def team_detail(request, slug):
    team = get_object_or_404(Team.objects.prefetch_related('memberships__animator', 'skills'), slug=slug)
    return render(request, 'teams/detail.html', {'team': team})


@staff_required
def animator_list(request):
    from apps.accounts.models import Role, User

    filter_kind = request.GET.get('filter', '')
    animators = User.objects.filter(role=Role.ANIMATOR).select_related('animator').prefetch_related(
        'memberships__team',
    )
    if filter_kind == 'available':
        busy_ids = Availability.objects.filter(
            kind=Availability.OFF, start__lte=timezone.now(), end__gte=timezone.now(),
        ).values_list('animator_id', flat=True)
        animators = animators.exclude(id__in=busy_ids)
    return render(request, 'teams/animators.html', {'animators': animators, 'active_filter': filter_kind})
