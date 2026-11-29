# HANDOFF — Zespół (pierwsza branża: Animatorzy)

OpenProject: https://projekty.sudomie.pl/projects/zespol/work_packages · docelowo https://zespol.sudomie.pl
(+ demo https://demo.zespol.sudomie.pl) · licencja MIT · repo docelowe GitHub `AltKorin/Zespol` (NIEUTWORZONE).

## Stan na 2026-11-30: aplikacja gotowa lokalnie, NIEOPUBLIKOWANA (czeka na „publikuj” od Konrada, #873)
- Konrad: „najpierw całość, potem publikacja”. Wszystko poza publikacją zrobione: #865–#872, #874 zamknięte.
- Testy 76/76, obchód przeglądarką 1440/390 px bez błędów, obraz Dockera zbudowany i uruchomiony lokalnie (healthy,
  https za proxy, whitenoise, cron). Audyt dodaj/zmień/usuń: `docs-weryfikacja.md` — bez dziur.
- Demo dla Magdy (animatorzy.sudomie.pl, `~/Claude/Agencja Animatorska`) zostaje nietknięte.

## Co jest
- Koordynator (React): Pulpit, Zapytania, Wydarzenia (+karta: obsada ze stawką, sprzęt, wiadomości, raport),
  Kalendarz, Tablica (statusy + oś dnia), Animatorzy (konta i role), Zespoły, Organizatorzy, Faktury, Wypłaty,
  Umiejętności, Sprzęt. Jedna `Lista` + jeden `Formularz` (pola z formularzy Django) dla prostych rzeczy.
- Telefon wykonawcy: /moje/ (Biorę / Nie mogę, meldunek, raport, wiadomości, zespół, dostępność).
- Zapytania: `POST /api/zapytania/` (token `ZAPYTANIA_TOKEN`, idempotentne po kluczu) ← chat_proxy sudomie.pl.
- Konto sudomie (core_sso, flaga `OIDC_ISSUER`), role z Konta wlasciciel/koordynator/wykonawca.
- Słownik branży `data/branze.json` (animatorzy / kelnerzy / sprzatanie), `BRANZA` w env.
- Demo = osobna instalacja (`DEMO=True`): `odswiez_demo` co godzinę, wejście jednym kliknięciem (decyzja Konrada:
  nie robimy podziału na firmy w jednej bazie).
- Kolory: Słownik Kolorów nr 193 (s. 124) jak animacje.sudomie.pl.

## Publikacja — postęp 2026-11-30 (Konrad: „działaj”)
- ✅ GitHub: https://github.com/AltKorin/Zespol (publiczne, CI zielone: testy z Postgresem, migracje, frontend, Docker).
- ✅ chat_proxy na GoDaddy (kopia `chat_proxy.py.bak-20261130-zespol`, restart OK, 422 na złe szczegóły = nowy kod).
  `ZESPOL_API_URL`/`ZESPOL_API_TOKEN` jeszcze NIEUSTAWIONE (czekają na serwer).
- ✅ sudomie.pl `ce20aab` wypchnięty (formularz „Zapytaj o termin”) — publikacja timerem 7:00 / ręcznym startem.
- ⏳ LXC: skrypt dla Konrada `deploy/lxc-zespol.sh` (poza repo; agent nie dostaje hypervisora).
- ⏳ Konto: commit `5f62835` (produkty.json + zespol) LOKALNIE — push i dostęp do konto-prod zablokowane przez
  klasyfikator (w Koncie leżą cudze niezatwierdzone zmiany sitemap). Logowanie przez Konto opcjonalne (flaga).
- ⏳ sudomie.pl `02908ff` (produkty, stopki, /open-source/, czat) LOKALNIE — push po uruchomieniu zespol.sudomie.pl,
  potem ponowne wgranie chat_proxy (wiersz o Zespole). Stopki zapisane lokalnie w Grafik 85f895e, HotelAgenda 243b41a,
  Kalendarz 72fcd56, FoodCost 9fca5af — pojadą z ich najbliższym wdrożeniem.

## Publikacja — lista kroków
1. GitHub: `gh repo create AltKorin/Zespol --public`, push `main` (sprawdzić, że `.env*`, `deploy/cloudflared*/` poza repo).
2. Serwer: LXC na ProxMox (najpierw sprawdzić zapełnienie puli LVM — 83% przy ostatnim pomiarze), `git clone`,
   `.env` + `.env.demo`, tunele `zespol` i `zespol-demo` (własny `cloudflared tunnel login`), `deploy/deploy.sh`,
   `deploy/deploy.sh demo`, `createsuperuser`, kopia w cronie hosta (`deploy/backup.sh`).
3. Konto sudomie: wpis `zespol` w `~/Claude/Konto/produkty.json` (role wlasciciel/koordynator/wykonawca) + klient OIDC.
   UWAGA: w Koncie leżą cudze niezatwierdzone zmiany (config/urls.py, konto/views.py) — nie commitować ich przy okazji.
4. sudomie.pl: commit `ce20aab` (formularz „Zapytaj o termin” + chat_proxy → Zespół) NIE wypchnięty.
   Push uruchamia publikację; chat_proxy wgrać na GoDaddy z kopią `.bak`, ustawić `ZESPOL_API_URL` / `ZESPOL_API_TOKEN`.
5. Strona produktu na sudomie.pl (/produkty/, /open-source/, czat) z UTM na linkach przychodzących — #873.

## Lokalnie
```sh
docker compose up -d postgres            # 127.0.0.1:5434 (5432 Kelnerska, 5433 demo animatorów)
.venv/bin/python manage.py migrate && .venv/bin/python manage.py seed_demo
(cd frontend && npm ci && npm run build)
VITE_DEV=0 .venv/bin/python manage.py runserver 127.0.0.1:8031   # koordynator / koordynator12345
.venv/bin/python manage.py test          # 76/76
```

## Gotcha
- Layout Inertii nie może się nazywać `inertia.html` (przesłania szablon pakietu → pusty ekran). Jest `panel.html`.
- Po `npm run build` restart `runserver` (django-vite trzyma manifest w pamięci → 404 na CSS/JS).
- `sr-only` (absolute) w tabeli przewijanej poziomo rozpycha stronę na telefonie — kontener musi mieć `relative`.
- Karty w siatce: `min-w-0`, inaczej najszerszy formularz rozpycha kartę ponad szerokość telefonu.
- Pole wielokrotnego wyboru nie może mieć przyciętego querysetu (`[:200]`) — Django nie filtruje po slice.
- Postgres nie przyjmuje NUL w tekście/JSON — `przyjmij()` czyści (znalazł Hypothesis).
- Healthcheck: `localhost` dodawany do `ALLOWED_HOSTS` w settings, `/zdrowie/` zwolnione z `SECURE_SSL_REDIRECT`.
- Panel serwisowy Django pod `/serwis/` (nie `/admin/`) — narzędzie dla nas, nie dla klienta.
- `pkill -f "runserver …"` zabija też własną powłokę (ten sam napis w poleceniu) — serwer z `--noreload` i plikiem PID.
