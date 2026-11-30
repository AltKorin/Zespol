from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

from apps.ops.zdrowie import zdrowie

urlpatterns = [
    path('serwis/', admin.site.urls),  # jazzmin — narzędzie serwisowe dla nas, nie panel klienta
    path('zdrowie/', zdrowie),
    path('robots.txt', TemplateView.as_view(template_name='robots.txt', content_type='text/plain')),

    path('', include('apps.ops.urls')),
    path('', include('apps.accounts.urls')),
    path('oidc/', include('core_sso.urls')),  # redirect_uri: /oidc/callback/
    path('', include('apps.panel.urls')),
    path('', include('apps.zapytania.urls')),
    path('moje/', include('apps.mobile.urls')),
    path('portal/', include('apps.portal.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
