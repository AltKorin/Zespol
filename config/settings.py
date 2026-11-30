import json
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / '.env')

SECRET_KEY = os.environ.get('SECRET_KEY', 'zmien-mnie-na-produkcji')
DEBUG = os.environ.get('DEBUG', 'False') == 'True'

# Hostowana wersja: zespol.sudomie.pl. Własna instalacja: ALLOWED_HOSTS=twoja.domena (po przecinku).
ALLOWED_HOSTS = [h.strip() for h in os.environ.get('ALLOWED_HOSTS', 'zespol.sudomie.pl').split(',') if h.strip()]
ALLOWED_HOSTS += ['localhost', '127.0.0.1']  # healthcheck Dockera (/zdrowie/) i praca lokalna

# Branża ze słownika data/branze.json (animatorzy / kelnerzy / sprzatanie) — słownictwo i rodzaje zleceń.
BRANZA = os.environ.get('BRANZA', 'animatorzy')
# Nazwa widoczna w panelu i mailach; puste = marka branży ze słownika.
BRAND = os.environ.get('BRAND') or json.loads((BASE_DIR / 'data' / 'branze.json').read_text('utf-8'))[BRANZA]['marka']

# Wymagane za reverse proxy (nginx) + Cloudflare Tunnel — inaczej Django
# odrzuca POST-y (HTMX) z powodu niezgodności Origin/Referer za proxy.
CSRF_TRUSTED_ORIGINS = [o for o in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',') if o]

# ── Tryb demonstracyjny ───────────────────────────────────────────────────────
# Pełny stos produkcyjny, tylko z danymi oznaczonymi jako przykładowe (fixtures
# demo/). Włącza pasek „wersja demonstracyjna" + noindex. NIE zmienia DEBUG —
# demo chodzi z DEBUG=False na tym samym stosie co produkcja.
#
# UWAGA (gotcha z wdrożenia Kelnerskiej): `sudomie.pl` ma zarządzany przez
# Cloudflare `robots.txt` (AI Crawl Control), który dokleja własne reguły PRZED
# regułami z originu — sam `Disallow: /` w robots.txt bywa nieskuteczny.
# Blokada indeksowania musi więc iść przez `<meta name="robots" content="noindex">`
# w `base.html` (patrz `{% if demo %}` tam), nie tylko przez robots.txt.
DEMO = os.environ.get('DEMO', 'False') == 'True'

# ── Zapytania ze strony (chat_proxy sudomie.pl → POST /api/zapytania/) ──
# Pusty = endpointu nie ma (flaga). Ten sam token w chat_proxy jako ZESPOL_API_TOKEN.
ZAPYTANIA_TOKEN = os.environ.get('ZAPYTANIA_TOKEN', '')
# Portal organizatora (hotele, ośrodki): link mailem bez hasła. Flaga domyślnie = DEMO (prod włącza Konrad).
PORTAL_ORGANIZATORA = os.environ.get('PORTAL_ORGANIZATORA', str(DEMO)) == 'True'
PORTAL_LINK_DNI = int(os.environ.get('PORTAL_LINK_DNI', '7'))            # ważność linku z maila
PORTAL_SESJA_DNI = int(os.environ.get('PORTAL_SESJA_DNI', '60'))         # jak długo hotel jest zalogowany
PORTAL_LINK_ODSTEP_MIN = int(os.environ.get('PORTAL_LINK_ODSTEP_MIN', '2'))  # najwyżej 1 mail z linkiem na tyle minut

# ── Logowanie przez Konto sudomie (OIDC, core_sso) ──
# Puste OIDC_ISSUER = przycisku „Zaloguj przez …” nie ma (flaga). Lokalne loginy zostają jako awaryjne.
OIDC_ISSUER = os.environ.get('OIDC_ISSUER', '').rstrip('/')
OIDC_DISCOVERY_URL = os.environ.get('OIDC_DISCOVERY_URL') or (OIDC_ISSUER + '/.well-known/openid-configuration/' if OIDC_ISSUER else '')
OIDC_CLIENT_ID = os.environ.get('OIDC_CLIENT_ID', '')
OIDC_CLIENT_SECRET = os.environ.get('OIDC_CLIENT_SECRET', '')
OIDC_NAZWA = os.environ.get('OIDC_NAZWA', 'Konto sudomie')
KONTO_URL = os.environ.get('KONTO_URL', 'https://konto.sudomie.pl')
SSO_PRODUKT = 'zespol'  # klucz w claimie firmy[].produkty (Konto: produkty.json)
SSO_FIRMA = os.environ.get('ZESPOL_FIRMA', '')  # instalacja jednej firmy: id firmy z Konta; puste = każda firma z dostępem
SSO_PO_ZALOGOWANIU = 'apps.accounts.sso.role_z_konta'
SSO_KOMUNIKATY = {
    'brak_firmy': 'Twoje konto nie należy do tej firmy. Poproś właściciela o zaproszenie w Koncie sudomie.',
    'brak_dostepu': 'Nie masz dostępu do panelu zespołu. Poproś właściciela o dostęp w Koncie sudomie.',
    'wylaczone': 'Twoje konto w panelu jest wyłączone. Skontaktuj się z koordynatorem.',
}

# ── Poczta ────────────────────────────────────────────────────────────────────
# Bez EMAIL_HOST maile lądują w konsoli. Demo NIGDY nie wysyła prawdziwej poczty, nawet z EMAIL_HOST w env:
# odwiedzający może dodać osobę klienta z dowolnym adresem → spam z no-reply@sudomie.pl.
EMAIL_HOST = os.environ.get('EMAIL_HOST', '')
if EMAIL_HOST and not DEMO:
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '465'))
    # mail.sudomie.pl:465 = SSL (CLAUDE.md: poczta systemowa rodziny sudomie); 587 = STARTTLS
    EMAIL_USE_SSL = EMAIL_PORT == 465
    EMAIL_USE_TLS = not EMAIL_USE_SSL
    EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
    EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
else:
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', f'{BRAND} <no-reply@sudomie.pl>')
# Gdzie trafia odpowiedź klienta na mail z no-reply (Reply-To), np. skrzynka koordynatora.
KONTAKT_EMAIL = os.environ.get('KONTAKT_EMAIL', '')

# ── Reguły biznesowe (patrz apps/events/services.py, R1-R8 w design_handoff/DJANGO_PLAN.md) ──
DAY_START_HOUR = int(os.environ.get('DAY_START_HOUR', '8'))   # oś godzinowa tablicy przydziałów
DAY_END_HOUR = int(os.environ.get('DAY_END_HOUR', '21'))
MELDUNEK_PRZED_MIN = int(os.environ.get('MELDUNEK_PRZED_MIN', '120'))  # od ilu minut przed startem można się meldować

INSTALLED_APPS = [
    # jazzmin MUSI być pierwszy — podmienia szablony django.contrib.admin
    'jazzmin',

    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'django.contrib.postgres',
    'django_vite',
    'inertia',

    'apps.accounts',
    'apps.teams',
    'apps.organizers',
    'apps.events',
    'apps.comms',
    'apps.billing',
    'apps.ops',
    'apps.mobile',
    'apps.panel',
    'apps.zapytania',
    'apps.portal',

    'simple_history',
    'core_sso',  # logowanie kontem sudomie (agency-platform-core)
]

AUTH_USER_MODEL = 'accounts.User'

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # statyczne bez nginx (w demie nginx po przebudowie dawał 502)
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    # Po AuthenticationMiddleware — bez tego history_user jest zawsze None.
    'simple_history.middleware.HistoryRequestMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'inertia.middleware.InertiaMiddleware',
    'config.middleware.WspolneDaneMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'config.context_processors.demo_mode',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# ── Inertia + Vite (ekrany w React; stare ekrany HTMX działają obok, migracja ekran po ekranie) ──
INERTIA_LAYOUT = 'panel.html'  # nie 'inertia.html': przesłoniłby szablon pakietu (pusty ekran)
DJANGO_VITE = {'default': {
    'dev_mode': os.environ.get('VITE_DEV', '1' if DEBUG else '0') == '1',
    'dev_server_port': 5173,
    'manifest_path': BASE_DIR / 'frontend' / 'dist' / 'manifest.json',
}}
# axios w Inertii wysyła token z ciasteczka XSRF-TOKEN w nagłówku X-XSRF-TOKEN (HTMX w base*.html też)
CSRF_COOKIE_NAME = 'XSRF-TOKEN'
CSRF_HEADER_NAME = 'HTTP_X_XSRF_TOKEN'
# własna nazwa: inne produkty sudomie na tej samej domenie nie nadpiszą sesji
SESSION_COOKIE_NAME = 'zespol_sesja'

# PostgreSQL — jak w Agencja Kelnerska Kaszuby: R4 (kolizje terminów animatora)
# wymaga ExclusionConstraint na tstzrange (rozszerzenie btree_gist), którego
# MySQL/SQLite nie mają. Hosting: ProxMox, więc pełna swoboda co do silnika.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME', 'zespol'),
        'USER': os.environ.get('DB_USER', 'zespol'),
        'PASSWORD': os.environ.get('DB_PASSWORD', 'zespol_dev'),
        'HOST': os.environ.get('DB_HOST', 'localhost'),
        'PORT': os.environ.get('DB_PORT', '5434'),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'pl'
TIME_ZONE = 'Europe/Warsaw'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'public' / 'static'
_EXTRA_STATIC = BASE_DIR / 'static'
STATICFILES_DIRS = [p for p in (_EXTRA_STATIC, BASE_DIR / 'frontend' / 'dist') if p.exists()]

# Nazwy plików statycznych z hashem treści — nginx serwuje /static/ z
# `Cache-Control: immutable`, więc nowa treść musi mieć nowy adres.
# UWAGA: `collectstatic` wywala się (i kontener nie wstanie, entrypoint.sh ma
# `set -e`), jeśli jakikolwiek `url()` w CSS wskazuje na nieistniejący plik.
# ManifestStaticFilesStorage tylko poza DEBUG — w dev/testach wymagałby
# `collectstatic` przed KAŻDYM `runserver`/`manage.py test`, bo bez zbudowanego
# manifestu `{% static %}` rzuca wyjątkiem zamiast po prostu zwrócić /static/x.
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    # Nazwy z hashem treści (cache na zawsze) tylko poza DEBUG — w dev/testach nie trzeba collectstatic.
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage' if DEBUG
                    else 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'public' / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = '/logowanie/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/logowanie/'

# Bezpieczeństwo (produkcja). Cloudflare Tunnel terminuje SSL na brzegu, nginx
# dostaje ruch po zwykłym HTTP wewnątrz sieci Dockera i ustawia
# X-Forwarded-Proto: https (patrz nginx/default.conf) — SECURE_PROXY_SSL_HEADER
# każe Django to zaufać, inaczej request.is_secure() zawsze zwróci False.
if not DEBUG:
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SECURE_BROWSER_XSS_FILTER = True
    X_FRAME_OPTIONS = 'DENY'
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = os.environ.get('SECURE_SSL_REDIRECT', 'False') == 'True'
    SECURE_REDIRECT_EXEMPT = [r'^zdrowie/$']  # healthcheck wewnątrz kontenera idzie po http
    SECURE_HSTS_SECONDS = int(os.environ.get('SECURE_HSTS_SECONDS', '0'))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True

# ── Jazzmin admin theme ───────────────────────────────────────────────────────
JAZZMIN_SETTINGS = {
    "site_title": BRAND,
    "site_header": f"Serwis — {BRAND}",
    "site_brand": BRAND,
    "welcome_sign": f"Serwis — {BRAND}",
    "show_sidebar": True,
    "navigation_expanded": True,
    "order_with_respect_to": [
        "events", "teams", "organizers", "accounts", "comms", "billing", "auth",
    ],
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "auth.group": "fas fa-users",
        "accounts.user": "fas fa-id-card",
        "accounts.animatorprofile": "fas fa-child",
        "accounts.loginevent": "fas fa-history",
        "teams.team": "fas fa-people-group",
        "teams.skill": "fas fa-star",
        "teams.teammembership": "fas fa-user-check",
        "teams.availability": "fas fa-calendar-xmark",
        "organizers.organizer": "fas fa-building",
        "events.event": "fas fa-calendar-day",
        "events.assignment": "fas fa-clipboard-check",
        "events.eventreport": "fas fa-file-lines",
        "events.equipment": "fas fa-box",
        "comms.message": "fas fa-comments",
        "comms.notification": "fas fa-bell",
        "comms.activitylog": "fas fa-list",
        "billing.invoice": "fas fa-file-invoice-dollar",
        "billing.payout": "fas fa-money-bill-wave",
    },
    "default_icon_parents": "fas fa-folder",
    "default_icon_children": "fas fa-circle",
}

JAZZMIN_UI_TWEAKS = {
    "navbar": "navbar-dark",
    "navbar_fixed": True,
    "sidebar_fixed": True,
    "sidebar": "sidebar-dark-navy",
    "accent": "accent-navy",
    "theme": "default",
    "dark_mode_theme": None,
}
