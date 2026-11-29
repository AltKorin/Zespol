from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('robots.txt', TemplateView.as_view(template_name='robots.txt', content_type='text/plain')),

    path('', include('apps.ops.urls')),
    path('', include('apps.accounts.urls')),
    path('', include('apps.panel.urls')),
    path('wydarzenia/', include('apps.events.urls')),  # tylko akcje animatora (telefon) — do przeniesienia w #868
    path('moje/', include('apps.mobile.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
