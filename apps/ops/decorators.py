from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from apps.accounts.models import Role


def staff_required(view_func):
    """Panel właściciela/koordynatora — patrz tabela uprawnień w DJANGO_PLAN.md."""
    @wraps(view_func)
    @login_required
    def wrapped(request, *args, **kwargs):
        if request.user.role not in (Role.OWNER, Role.COORDINATOR):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)
    return wrapped
