# Zespół

[![CI](https://github.com/AltKorin/Zespol/actions/workflows/ci.yml/badge.svg)](https://github.com/AltKorin/Zespol/actions/workflows/ci.yml)

Panel do prowadzenia zespołów zleceniowych — open source (MIT). Pierwsza branża: **animatorzy** (imprezy dla dzieci,
animacje w hotelach i ośrodkach). Słownictwo i rodzaje zleceń w `data/branze.json`, więc ta sama aplikacja obsłuży
też obsługę kelnerską albo sprzątanie (`BRANZA=kelnerzy|sprzatanie`).

- **koordynator (panel)** — pulpit „co dziś”, zapytania ze strony, wydarzenia, kalendarz, tablica przydziałów
  (statusy i oś dnia), ludzie i role, zespoły (też firmy partnerskie), organizatorzy, faktury, wypłaty, sprzęt,
- **wykonawca (telefon)** — propozycje „Biorę / Nie mogę”, meldunek na miejscu, raport po wydarzeniu,
  wiadomości zespołu, niedostępność,
- **reguły** — nikt nie ma dwóch zleceń naraz (blokada w bazie), propozycje wygasają, przypomnienia, wypłaty miesięczne,
- **zapytania ze strony** — `POST /api/zapytania/` (token, idempotentne), jedno kliknięcie „Zamień na wydarzenie”,
- **logowanie kontem sudomie** (OIDC, opcjonalnie), historia zmian na danych biznesowych, dziennik logowań,
- **instalacja demo** — wejście jednym kliknięciem, dane wracają co godzinę.

Hostowana wersja: <https://zespol.sudomie.pl>.

## Stos

Django 6.1, Inertia.js (`inertia-django`) + React 19 + Tailwind + shadcn/ui (Vite), PostgreSQL 16 (wymagany —
`ExclusionConstraint` na zakresach czasu), django-simple-history, whitenoise, gunicorn.

## Uruchomienie lokalnie

```sh
cp .env.example .env && sed -i 's/^DEBUG=False/DEBUG=True/' .env
docker compose up -d postgres                  # baza na 127.0.0.1:5434
python -m venv .venv && .venv/bin/pip install -r requirements.txt
(cd frontend && npm ci && npm run build)
.venv/bin/python manage.py migrate && .venv/bin/python manage.py seed_demo
VITE_DEV=0 .venv/bin/python manage.py runserver   # koordynator / koordynator12345, animator1 / animator12345
```

Testy: `.venv/bin/python manage.py test` (prawa biznesowe z Hypothesis, testy negatywne i uprawnień).
Wdrożenie (Docker, tunel Cloudflare, instalacja demo, kopie): [`WDROZENIE.md`](WDROZENIE.md).
Weryfikacja i audyt funkcji: [`docs-weryfikacja.md`](docs-weryfikacja.md).

## Licencja

MIT — plik `LICENSE`. Prawa: Komorowski & Windorpski sp. z o.o.
