# HANDOFF — Zespół (pierwsza branża: Animatorzy)

OpenProject: https://projekty.sudomie.pl/projects/zespol/work_packages · docelowo https://zespol.sudomie.pl
(+ demo https://zespol-demo.sudomie.pl) · licencja MIT · repo docelowe GitHub `AltKorin/Zespol` (NIEUTWORZONE).

## NA ŻYWO od 2026-11-30 ~01:20
- **https://zespol.sudomie.pl** (produkcja, pusta — dane wpisuje Konrad) i **https://zespol-demo.sudomie.pl**
  (`DEMO=True`, reset co godzinę). Kod: https://github.com/AltKorin/Zespol (publiczne, CI zielone).
- Serwer: LXC **115** `zespol` na proxmox-hp, IP **192.168.1.83** (DHCP — rezerwacja na routerze do zrobienia przez
  Konrada), alias `zespol-prod`, klucz `~/.ssh/id_ed25519_zespol`, katalog `/opt/zespol` (git clone z GitHuba).
  Projekty compose: `zespol` (.env, :8096) i `zespol-demo` (.env.demo, :8098). Konto właściciela `konrad` — hasło
  w `/root/zespol-konta.txt` (600). Kopia bazy: cron LXC 03:20 → `/opt/zespol/deploy/backups/` (700, 14 dni).
- Tunele (z terminala, własny `tunnel login`, cert w `/root/.cloudflared/cert.pem` 600): `zespol`
  8c6e70b6-974e-4ea4-8f30-d8fac9b7776d, `zespol-demo` 5c007035-aeb3-45fd-af33-5831b88e0f00; config w
  `deploy/cloudflared*/` (uid 65532, 400).
- Zapytania ze strony działają produkcyjnie (test e2e 2026-11-30: formularz → chat_proxy → panel; testowe zapytanie
  usunięte). chat_proxy na GoDaddy ma `ZESPOL_API_URL` + `ZESPOL_API_TOKEN` (= `ZAPYTANIA_TOKEN` z `/opt/zespol/.env`).
- Aktualizacja: `ssh zespol-prod 'cd /opt/zespol && git pull && deploy/deploy.sh && deploy/deploy.sh demo'`.
- **Konto sudomie podpięte (2026-11-30):** produkt `zespol` w Koncie (PR AltKorin/Konto#1 scalony przez Konrada,
  na konto-prod wgrany sam produkty.json + wczytaj_produkty), klient OIDC `zespol`, w `/opt/zespol/.env`: `OIDC_*` +
  `ZESPOL_FIRMA=9e298e92-ea82-43b0-9a0e-0825cfb98061` (Komorowski & Windorpski Sp z o.o., Konrad właściciel,
  dostęp zespol:wlasciciel). Demo bez OIDC. Konto wiąże po (issuer, sub) — logowanie przez Konto tworzy NOWE konto
  w Zespole (lokalne `konrad` zostaje jako awaryjne). Ludzi dodaje się w Koncie: Firma → Zespół → rola w „Zespół”.
- Poczta działa: `mail.sudomie.pl:465` SSL, nadawca `Animatorzy <no-reply@sudomie.pl>`, Reply-To kontakt@sudomie.pl
  (hasło przeniesione z .env Konta skryptem `deploy/poczta-z-konta.sh`, poza repo). Otwarte: rezerwacja DHCP 192.168.1.83. W ~/Claude/Konto nadal leżą cudze niezatwierdzone zmiany sitemap (wdrożone 23.11) — nie ruszane.
- Demo dla Magdy (animatorzy.sudomie.pl) nietknięte.
- **2026-11-30 (popołudnie):** #886 kalendarz tygodniowy, #887 meldunek per osoba (migracja `events.0005`), #891 menu
  w jednej linii, #892 nazwy źródeł zapytań — — **wdrożone na prod+demo** (798904a, kopia `deploy/backups/zespol-2026-11-30.sql.gz`
  przed migracją). SSH na `zespol-prod` z sesji agenta blokuje klasyfikator — wdrożenie robi Konrad przez `! ssh …`.

## Co jest
- Koordynator (React): Pulpit, Zapytania, Wydarzenia (+karta: obsada ze stawką, kto na miejscu, sprzęt, wiadomości,
  raport), Kalendarz (miesiąc / tydzień `?widok=tydzien&od=`), Tablica (statusy + oś dnia), Animatorzy (konta i role), Zespoły, Organizatorzy, Faktury, Wypłaty,
  Umiejętności, Sprzęt (te trzy + Wyloguj pod „Więcej” od xl; poniżej xl wszystko pod „Menu”). Jedna `Lista` + jeden `Formularz` (pola z formularzy Django) dla prostych rzeczy.
- Telefon wykonawcy: /moje/ (Biorę / Nie mogę, meldunek per osoba, raport, wiadomości, zespół z obecnością, dostępność).
- Meldunek: `CheckIn.animator` + `UniqueConstraint(assignment, animator)`; `Assignment.obecnosc()` = [(osoba, czas|None)].
  Stare meldunki z `animator=None`: przy przydziale osobistym liczą się dla tej osoby, przy zespołowym nie wiadomo kto.
- **Portal organizatora (#889)** — `apps/portal`, spec `docs/portal-organizatora.md`: hotel widzi swój sezon, zamawia
  termin (→ Zapytania, źródło `portal`), pisze przy wydarzeniu. Logowanie linkiem mailem (bez hasła, osoby NIE są
  kontami Django). Osoby klientów: `/kontakty/` (z Organizatorów). Flaga `PORTAL_ORGANIZATORA` = domyślnie `DEMO`
  (demo: włączony + „Wejdź jako hotel”; **prod: włączony 2026-11-30** — `PORTAL_ORGANIZATORA=True` w `/opt/zespol/.env`,
  odpowiedzi hoteli → `KONTAKT_EMAIL=kontakt@sudomie.pl`).
- **Wykaz współpracy = Organizatorzy:** kolejność Kluczowy → Aktywny → Nowy → Uśpiony (status = „Współpraca”),
  kolumna „W portalu” (zaproszone / ostatnio), przycisk „Zaproś” → `/kontakty/nowy/?organizator=<id>`. Mail sam
  wybiera treść: osoba, która nie była w portalu (`ostatnio` puste) → zaproszenie, bywalec → zwykły link.
- **Nowa instalacja nie jest pusta:** migracja `teams.0003` dopisuje umiejętności ze słownika branży (`data/branze.json`,
  get_or_create, cofnięcie nic nie usuwa). Pusta lista wyboru w formularzu → link „Dodaj …” (`DODAJ` w
  `apps/panel/formularze.py`); karta wydarzenia: „Nie ma jeszcze zespołów / kont / sprzętu” z linkiem.
- Słownik źródeł zapytań `data/zrodla.json` (nieznane źródło pokazuje się jak jest).
- Zapytania: `POST /api/zapytania/` (token `ZAPYTANIA_TOKEN`, idempotentne po kluczu) ← chat_proxy sudomie.pl.
- Konto sudomie (core_sso, flaga `OIDC_ISSUER`), role z Konta wlasciciel/koordynator/wykonawca.
- Słownik branży `data/branze.json` (animatorzy / kelnerzy / sprzatanie), `BRANZA` w env.
- Demo = osobna instalacja (`DEMO=True`): `odswiez_demo` co godzinę, wejście jednym kliknięciem (decyzja Konrada:
  nie robimy podziału na firmy w jednej bazie).
- Kolory: Słownik Kolorów nr 193 (s. 124) jak animacje.sudomie.pl.

## Lokalnie
```sh
docker compose up -d postgres            # 127.0.0.1:5434 (5432 Kelnerska, 5433 demo animatorów)
.venv/bin/python manage.py migrate && .venv/bin/python manage.py seed_demo --flush   # bez --flush drugi raz: duplikat klucza zapytania
(cd frontend && npm ci && npm run build)
VITE_DEV=0 .venv/bin/python manage.py runserver 127.0.0.1:8031   # koordynator / koordynator12345
.venv/bin/python manage.py test          # 103/103
```

## Gotcha
- **Cloudflare Universal SSL obejmuje jeden poziom** (`*.sudomie.pl`): `demo.zespol.sudomie.pl` → TLS handshake
  failure. Demo pod `zespol-demo.sudomie.pl`.
- **Cloudflare 1010** (Browser Integrity Check) blokuje User-Agent `Python-urllib` — chat_proxy wysyła własny UA.
- GoDaddy: `cloudlinux-selector set --env-vars` ZASTĘPUJE wszystkie zmienne aplikacji — scalać z `get` (Python 3.6!).
- Layout Inertii nie może się nazywać `inertia.html` (przesłania szablon pakietu → pusty ekran). Jest `panel.html`.
- Po `npm run build` restart `runserver` (django-vite trzyma manifest w pamięci → 404 na CSS/JS).
- `sr-only` (absolute) w tabeli przewijanej poziomo rozpycha stronę na telefonie — kontener musi mieć `relative`.
- Karty w siatce: `min-w-0`, inaczej najszerszy formularz rozpycha kartę ponad szerokość telefonu.
- Pole wielokrotnego wyboru nie może mieć przyciętego querysetu (`[:200]`) — Django nie filtruje po slice.
- Postgres nie przyjmuje NUL w tekście/JSON — `przyjmij()` czyści (znalazł Hypothesis).
- Healthcheck: `localhost` dodawany do `ALLOWED_HOSTS` w settings, `/zdrowie/` zwolnione z `SECURE_SSL_REDIRECT`.
- Panel serwisowy Django pod `/serwis/` (nie `/admin/`) — narzędzie dla nas, nie dla klienta.
- `pkill -f "runserver …"` zabija też własną powłokę (ten sam napis w poleceniu) — serwer z `--noreload` i plikiem PID.
- Ręczny POST z Playwrighta na https: potrzebne `X-XSRF-TOKEN` + `Origin`/`Referer` (inaczej 403 CSRF, który wygląda
  jak „akcja odrzucona”). Sprawdzaj status odpowiedzi.
- Playwright NIE jest w `.venv` projektu — do obchodu osobny venv (`pip install playwright`; przeglądarki są w
  `~/.cache/ms-playwright`, headless shell v1255 pasuje do bieżącej wersji).
- Nagłówek koordynatora mieści się w jednej linii z zapasem ~100 px przy 1280 — nowa pozycja menu = pod „Więcej”
  albo sprawdzić szerokość (font systemowy na Macu/iPhonie jest szerszy niż w Chromium na Linuksie).
- Menu w `popover`: link do bieżącej strony nie przemontowuje Layoutu → `zamknijPopover` na kliknięciu.
- Kalendarz: rok spoza 2000–2100 = bieżący (rok 9999 + 7 dni → OverflowError → 500, łapane w obu widokach).
- Demo nigdy nie wysyła prawdziwej poczty (`EMAIL_HOST and not DEMO` w settings) — odwiedzający może dodać osobę
  klienta z dowolnym adresem; bez tej blokady demo byłoby bramką spamu z no-reply@sudomie.pl.
- Portal: każde żądanie sprawdza `OsobaOrganizatora.klucz` z sesji — `uniewaznij()` albo usunięcie osoby odcina od razu.
  GET linku `/portal/wejdz/<token>/` tylko pokazuje przycisk (skanery poczty hoteli otwierają linki), loguje POST.
- Pola formularzy w panelu mają `text-sm` (14 px) → iOS powiększa stronę przy wpisywaniu; portal ma `POLE_PORTALU`
  (16 px). Panel do ujednolicenia przy okazji (#896).
- Okno meldunku (`Assignment.okno_meldunku()`, `MELDUNEK_PRZED_MIN` w env, domyślnie 120) liczy serwer — ta sama
  funkcja dla przycisku, zapisu i widoczności obecności na karcie koordynatora.
