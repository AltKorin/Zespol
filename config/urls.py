from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

from apps.teams import views as teams_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('robots.txt', TemplateView.as_view(template_name='robots.txt', content_type='text/plain')),

    path('', include('apps.ops.urls')),
    path('', include('apps.accounts.urls')),

    path('wydarzenia/', include('apps.events.urls')),
    path('zespoly/', include('apps.teams.urls')),
    path('animatorzy/', teams_views.animator_list, name='animator_list'),
    path('organizatorzy/', include('apps.organizers.urls')),
    path('rozliczenia/', include('apps.billing.urls')),
    path('moje/', include('apps.mobile.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
