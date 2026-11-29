# Zespół

Panel do prowadzenia zespołów zleceniowych. Pierwsza branża: **animatorzy** (imprezy dla dzieci,
animacje w hotelach i ośrodkach).

- **koordynator** — pulpit „co dziś”, kalendarz wydarzeń, tablica przydziałów, organizatorzy, zespoły, rozliczenia,
- **animator (telefon)** — moje zlecenia, potwierdź/odrzuć, dostępność, meldunek na miejscu,
- **reguły** — animator nie może mieć dwóch zleceń naraz (twarda blokada w bazie), propozycje wygasają, przypomnienia.

Hostowana wersja: <https://zespol.sudomie.pl>.

## Stos

Django 6, PostgreSQL 16 (wymagany — `ExclusionConstraint` na zakresach czasu), django-simple-history.

## Uruchomienie lokalnie

```sh
cp .env.example .env              # DEBUG=True do pracy lokalnej
docker compose up -d postgres     # baza na 127.0.0.1:5434
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo   # dane przykładowe
.venv/bin/python manage.py runserver
```

Testy: `.venv/bin/python manage.py test`.

## Licencja

MIT — plik `LICENSE`. Prawa: Komorowski & Windorpski sp. z o.o.
