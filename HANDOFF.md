# HANDOFF — Zespół (pierwsza branża: Animatorzy)

OpenProject: https://projekty.sudomie.pl/projects/zespol/work_packages · docelowo https://zespol.sudomie.pl ·
licencja MIT · repo docelowe GitHub `AltKorin/Zespol` (jeszcze nieutworzone, #873).

## Skąd i po co (2026-11-29)
- Kod z dema `~/Claude/Agencja Animatorska` (animatorzy.sudomie.pl — **zostaje bez zmian**, nie ruszać).
- Konrad: „nowa wersja do podpięcia na naszej stronie z animacjami; używamy, reklamujemy, open source”.
  Nazwa domeny „zespół”, bo produkt ma się rozszerzać na obsługę kelnerską i sprzątanie
  (projekty `Strona Kaszubska Agencja Kelnerska`, Sprzątająca). Branża = słownik w pliku danych (#866).

## Stan
- Backend 1:1 z dema (modele, serwisy, reguły R1–R8, 12 testów) + Django 6.1.
- **React obok HTMX**: Inertia + Vite + shadcn (wzór Kalendarz). W React: **Pulpit**. Reszta to jeszcze szablony
  HTMX — w `frontend/src/components/Layout.tsx` flaga `react: false` = zwykły link. Migracja ekran po ekranie (#867, #868).
- Nazwa w panelu: `BRAND` (env, domyślnie „Animatorzy”). Nadawca maili: `"<BRAND> <no-reply@sudomie.pl>"`.
- Kolory: Słownik Kolorów **nr 193 (s. 124)**, te same co animacje.sudomie.pl (`sudomie.pl/docs/serwisy-kolory.md`),
  rozjaśnione pod panel (`frontend/src/index.css`). Wybrane dla spójności strona ↔ panel.

## Lokalnie
```sh
docker compose up -d postgres            # 127.0.0.1:5434 (5432 Kelnerska, 5433 demo animatorów)
.venv/bin/python manage.py migrate && .venv/bin/python manage.py seed_demo
(cd frontend && npm ci && npm run build)
VITE_DEV=0 .venv/bin/python manage.py runserver 127.0.0.1:8031   # koordynator / koordynator12345
.venv/bin/python manage.py test          # 12/12
```
`.env` lokalny (`DEBUG=True`) jest wymagany do testów — bez niego ManifestStaticFilesStorage wywala smoke testy.

## Gotcha
- **Layout Inertii nie może się nazywać `inertia.html`** — przesłania szablon pakietu inertia-django, który wstawia
  `<div id="app" data-page>`; efekt: pusty ekran i `Cannot read properties of null (reading 'component')`. Jest `panel.html`.
- CSRF: ciasteczko `XSRF-TOKEN`, nagłówek `X-XSRF-TOKEN` — HTMX w `base*.html` przestawiony na ten sam nagłówek.
- Po `npm run build` zrestartuj `runserver` — django-vite trzyma manifest w pamięci (stare hashe → 404 na CSS/JS).
- `ActivityLog.verb` w bazie po angielsku; po polsku mapuje `CZYNNOSCI` w `apps/ops/views.py` (demo pokazywało surowe kody).
- Dockerfile/compose to jeszcze wersja z dema (bez etapu `node`, nginx) — do przerobienia w #872 wg Kalendarza.

## Kolejka
#866 słownik branży → #867 ekrany koordynatora → #868 telefon animatora → #869 zapytania z animacje.sudomie.pl →
#870 Konto sudomie + audyt → #871 demo → #872 wdrożenie → #873 strona produktu + repo publiczne → #874 audyt CRUD.
