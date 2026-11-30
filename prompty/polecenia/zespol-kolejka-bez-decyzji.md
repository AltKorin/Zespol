---
status: ready-to-delegate
projekt: zespol (OpenProject https://projekty.sudomie.pl/projects/zespol/work_packages)
data: 2026-11-30
zadania: "#886, #887, #891, #892"
---

# Zespół — kolejka bez decyzji Konrada (4 zadania)

## Cel
Domknąć w panelu Zespół (https://zespol.sudomie.pl, kod `~/Claude/Zespol`, MIT, GitHub AltKorin/Zespol) cztery
zadania, które nie czekają na decyzję właściciela, i wdrożyć je na produkcję + demo. Zadania #888 (PDF faktur),
#889 (portal organizatora) i #890 (SMS) **nie ruszać** — czekają na Konrada (koszt / kierunek).

Zacznij od `~/Claude/Zespol/HANDOFF.md` i `docs-weryfikacja.md` (tabela audytu dodaj/zmień/usuń, luki z dema).
Workflow i standardy: `~/Claude/CLAUDE.md` (OpenProject jako kolejka, MWG dla frontendu, Hypothesis dla praw,
audyt CRUD, feature flags, blue/green migracje, HANDOFF/SUMMARY na koniec).

## Stos i wzorce do skopiowania
- Django 6.1 + Inertia (`inertia-django`) + React 19 + Tailwind + shadcn, PostgreSQL 16, Vite (`frontend/`).
- Widok Inertii = cienka warstwa nad serwisem: `apps/panel/views.py::kalendarz` + `frontend/src/pages/Kalendarz.tsx`.
- Oś godzin z pozycjami w % policzonymi w Pythonie (czas LOKALNY): `apps/ops/queries.py::timeline_lanes`
  + sekcja „Oś dnia” w `frontend/src/pages/Tablica.tsx`.
- Wspólne typy/format: `frontend/src/lib/typy.ts` (`Wydarzenie`), `frontend/src/lib/format.ts`, `components/Etykieta.tsx`.
- Menu: `frontend/src/components/Layout.tsx` (`MENU`, `MENU_TELEFON`; licznik nowych zapytań).
- Telefon wykonawcy: `apps/mobile/views.py` (każde zlecenie przez `moj_przydzial()` — cudze = 404), `pages/MojZespol.tsx`.
- Zapytania: `apps/zapytania/views.py::lista`, `pages/Zapytania.tsx`; źródła: `zapytanie-animacje` (chat_proxy
  sudomie.pl), `telefon / mail` (ręcznie, `ZapytanieRecznieForm`).
- Testy: `manage.py test` (Django TestCase; Hypothesis → `hypothesis.extra.django.TestCase`). Wzory:
  `apps/mobile/tests.py` (negatywne, cudze = 404), `apps/zapytania/test_zapytania_laws.py` (prawa + Hypothesis).

## Kroki
1. **#886 Widok tygodniowy kalendarza.** `GET /kalendarz/?widok=tydzien&od=RRRR-MM-DD` (albo osobny `/kalendarz/tydzien/`):
   7 kolumn × oś godzin `DAY_START_HOUR..DAY_END_HOUR` (settings, z env), bloki wydarzeń w % (jak `timeline_lanes`,
   `timezone.localtime`!), przełącznik Miesiąc / Tydzień, nawigacja ←/Dziś/→, filtr zespołu jak w miesiącu.
   Telefon (390 px): lista dni jak w widoku miesiąca (`md:hidden`). Test: zły parametr `od` nie daje 500.
2. **#887 Meldunek per osoba.** Dziś `CheckIn` wisi na `Assignment` zespołu (nie wiadomo KTO się zameldował).
   Migracja addytywna: `CheckIn.animator` (FK User, null=True) — stare rekordy zostają z null (blue/green, bez
   backfillu na siłę). `apps/mobile/views.py::melduje`: zapisuje `animator=request.user`; idempotencja **per osoba**
   (dziś: jeden meldunek na przydział — zmienić na jeden na (przydział, osoba)). `my_team`: status per członek
   („zameldowana 9:58” / „brak”). Karta wydarzenia koordynatora: kto z zespołu jest na miejscu.
   Testy: meldunek przydziału ZESPOŁOWEGO przez członka zespołu; drugi członek melduje się osobno; osoba spoza zespołu
   = 404; podwójny klik tej samej osoby = jeden rekord.
3. **#891 Menu koordynatora** (11 pozycji zawija się na 2 linie przy 1280 px, 4 linie na telefonie). Propozycja:
   rzadko używane (Umiejętności, Sprzęt) do „Ustawienia ▾” (natywny `<details>` albo `popover` — sprawdź MWG:
   `npx -y modern-web-guidance@latest search "disclosure menu"`); na telefonie menu zwijane. Bez nowych zależności.
4. **#892 Przyjazna nazwa źródła zapytania.** Słownik źródło → nazwa (np. `zapytanie-animacje` → „animacje.sudomie.pl”,
   `telefon / mail` → „telefon / mail”), nieznane źródło pokazuje się jak jest. Najlepiej w pliku danych obok
   `data/branze.json` (zasada: bez hardcoded values).

## Znane pułapki (z wdrożenia 2026-11-29/30)
- Layout Inertii nazywa się `templates/panel.html` — NIE `inertia.html` (przesłania szablon pakietu → pusty ekran).
- Po `npm run build` zrestartuj `runserver` (django-vite trzyma manifest w pamięci → 404 na CSS/JS).
- Lokalnie: `docker compose up -d postgres` (127.0.0.1:5434), `.env` z `DEBUG=True` wymagany do testów.
- Karty w siatce: `min-w-0`; tabela przewijana poziomo: kontener `relative` (inaczej `sr-only` rozpycha stronę).
- Godziny ZAWSZE `timezone.localtime(...)` — demo liczyło w UTC (bloki przesunięte o 1–2 h).
- `Event.is_unstaffed` celowo `False` dla minionych/odwołanych/rozliczonych — nie „poprawiaj”.
- Playwright: nawigacja Inertii to `pushState` (czekaj `wait_for_function("location.pathname==…")`, nie `wait_for_url`);
  selektor `button[type=submit]` łapie „Wyloguj” w nagłówku — używaj `get_by_role("button", name=…)`.
- `pkill -f "runserver …"` zabija własną powłokę — serwer z `--noreload` + plik PID.
- Demo resetuje się co godzinę (`odswiez_demo`); nowe tabele/modele dopisz do `seed_demo._flush`, jeśli trzymają dane.

## Wdrożenie (po zielonych testach)
`git push` na `main` Zespołu (CI: testy z Postgresem, migracje, frontend, obraz). Serwer: LXC 115, alias `zespol-prod`:
`ssh zespol-prod 'cd /opt/zespol && git pull && deploy/deploy.sh && deploy/deploy.sh demo'` (migracje robi kontener;
sprawdź `docker compose ps` = healthy i https://zespol.sudomie.pl/zdrowie/ → ok). Przed migracją #887:
`ssh zespol-prod 'cd /opt/zespol && deploy/backup.sh'`.

## Definition of Done
- Każde zadanie: testy (w tym negatywne) zielone lokalnie i w CI, obchód przeglądarką 1440 i 390 px bez błędów JS
  i bez poziomego przewijania, sekcja `### Modern Web Guidance` w odpowiedzi (które przewodniki zadecydowały).
- `docs-weryfikacja.md`: zaktualizowana tabela audytu, jeśli doszła rzecz albo operacja.
- OpenProject: `op.py move <#> w-toku` przy starcie, na koniec `op.py comment <#> "<co, commit, testy>"` +
  `op.py move <#> zrobione`; każda nowa nieskończona rzecz / content-gap → `op.py add zespol …`.
- `HANDOFF.md` (stan, nowe gotcha) i `SUMMARY.md` (sekcja `## Sesja RRRR-MM-DD` wg formatu z CLAUDE.md) —
  **szczególnie nowo odkryte pułapki i luki**; to najważniejsza informacja dla kolejnej sesji.
- Wdrożone na produkcję i demo, sprawdzone na żywo.
