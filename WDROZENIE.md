# Wdrożenie Zespołu (Docker)

Potrzebujesz: Docker Engine 24+ z Compose v2, ~1 GB RAM na instalację, domeny (tunel Cloudflare albo własne
reverse proxy z HTTPS). Wszystko robisz w katalogu projektu po `git clone`.

## 1. Przygotowanie

```sh
cp .env.example .env
python3 -c "import secrets;print(secrets.token_urlsafe(50))"   # → SECRET_KEY
```

W `.env` ustaw co najmniej: `SECRET_KEY`, `DB_PASSWORD`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` (z https),
`BRANZA` (animatorzy / kelnerzy / sprzatanie). `deploy/deploy.sh` odmówi startu, dopóki zostały wartości `replace-with…`.

Za reverse proxy / Cloudflare Tunnel `SECURE_SSL_REDIRECT=True` działa, bo `settings.py` ufa nagłówkowi
`X-Forwarded-Proto` (oba ustawienia razem — inaczej pętla przekierowań). Pierwsze uruchomienie na laptopie bez HTTPS:
`SECURE_SSL_REDIRECT=False`, `ALLOWED_HOSTS=localhost`.

## 2. Start

```sh
deploy/deploy.sh                      # build + up + czeka na healthcheck
curl -fsS http://127.0.0.1:8096/zdrowie/   # "ok"
docker compose exec web python manage.py createsuperuser   # konto serwisowe; panel serwisowy: /serwis/
```

Pierwsze konto to konto serwisowe (nasze). Właściciela i koordynatorów zakłada się potem **w panelu**
(Animatorzy → Dodaj, rola) albo przez Konto sudomie (sekcja 3). Kontenery: `postgres`, `web` (gunicorn + whitenoise,
migracje przy starcie), `cron` (wygasanie propozycji co 5 min, przypomnienia, statusy, wypłaty 1. dnia miesiąca,
reset demo co godzinę — przy `DEMO=False` nic nie robi).

## 3. Logowanie przez Konto sudomie (opcjonalne)

W Koncie: produkt `zespol` w `produkty.json` z rolami `wlasciciel`, `koordynator`, `wykonawca`
(`manage.py wczytaj_produkty`), potem klient OIDC z `redirect_uri` `https://<domena>/oidc/callback/`.
Do `.env` Zespołu: `OIDC_ISSUER=https://konto.sudomie.pl/o`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`,
`ZESPOL_FIRMA=<id firmy>` (instalacja jednej firmy). Puste `OIDC_ISSUER` = tylko loginy lokalne.

## 4. Tunel Cloudflare (ProxMox, bez otwierania portów)

```sh
cloudflared tunnel login                       # własny login w terminalu — nie pożyczaj cert.pem z innego projektu
cloudflared tunnel create zespol
cloudflared tunnel route dns zespol zespol.sudomie.pl
mkdir -p deploy/cloudflared && cp ~/.cloudflared/<uuid>.json deploy/cloudflared/
cat > deploy/cloudflared/config.yml <<'EOF'
tunnel: <uuid>
credentials-file: /etc/cloudflared/<uuid>.json
ingress:
  - hostname: zespol.sudomie.pl
    service: http://web:8000
  - service: http_status:404
EOF
deploy/deploy.sh                               # wykryje config.yml i włączy profil „tunnel”
```

Bez nginx: statyczne pliki serwuje whitenoise (nazwy z hashem, cache na rok), więc nie ma pułapki z demo
„po przebudowie nginx trzyma stary IP → 502”.

## 5. Instalacja demo na tym samym hoście

```sh
cp .env.example .env.demo
# w .env.demo: DEMO=True, ALLOWED_HOSTS=zespol-demo.sudomie.pl, CSRF_TRUSTED_ORIGINS=https://zespol-demo.sudomie.pl,
# DB_HOST_PORT=127.0.0.1:5435, HTTP_PORT=127.0.0.1:8098, ENV_FILE=.env.demo, TUNEL_DIR=./deploy/cloudflared-demo,
# EMAIL_HOST= (puste — demo nie wysyła maili), ZAPYTANIA_TOKEN= (puste)
deploy/deploy.sh demo                          # projekt compose zespol-demo, osobna baza, zasiewa dane przykładowe
```

Strona logowania demo ma przyciski „Wejdź jako koordynator / animator”. Dane wracają do stanu początkowego co godzinę
(minuta 17), historia zmian demo jest czyszczona przy resecie.

## 6. Kopie zapasowe

```sh
deploy/backup.sh          # deploy/backups/zespol-RRRR-MM-DD.sql.gz, 14 ostatnich
# cron hosta: 0 3 * * * cd /opt/zespol && deploy/backup.sh >> deploy/backups/backup.log 2>&1
gunzip -c deploy/backups/zespol-2026-12-01.sql.gz | docker compose exec -T postgres psql -U zespol zespol   # odtworzenie do pustej bazy
```

## 7. Aktualizacja

```sh
git pull && deploy/deploy.sh          # migracje robi kontener przy starcie
deploy/deploy.sh demo                 # demo osobno
```

## 8. Zapytania ze strony (chat_proxy sudomie.pl)

`ZAPYTANIA_TOKEN` w `.env` Zespołu i ten sam token jako `ZESPOL_API_TOKEN` + `ZESPOL_API_URL=https://zespol.sudomie.pl/api/zapytania/`
w zmiennych chat_proxy (cPanel → Setup Python App). Bez nich formularz na stronie działa jak dotąd (mail + plik).
Sprawdzenie: `curl -X POST https://zespol.sudomie.pl/api/zapytania/` → 401 (endpoint jest, token wymagany).

## Typowe problemy

| Objaw | Przyczyna |
|---|---|
| `web` unhealthy, w logach `DisallowedHost` | literówka w `ALLOWED_HOSTS` (localhost dla healthchecka jest dodawany sam) |
| pętla przekierowań | proxy nie wysyła `X-Forwarded-Proto: https` |
| POST z panelu → 403 | `CSRF_TRUSTED_ORIGINS` bez `https://` albo z innym adresem |
| TLS „handshake failure” na `demo.zespol.sudomie.pl` | darmowy certyfikat Cloudflare obejmuje jeden poziom (`*.sudomie.pl`) — demo pod `zespol-demo.sudomie.pl` |
| druga instalacja nadpisuje pierwszą | brak `-p zespol-demo` / `--env-file .env.demo` (używaj `deploy/deploy.sh demo`) |
