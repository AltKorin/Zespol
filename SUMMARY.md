# SUMMARY — Zespół

## Sesja 2026-11-29
### Zrobiono
- Decyzja Konrada: demo animatorzy.sudomie.pl zostaje; nowa wersja open source „Zespół” (zespol.sudomie.pl),
  pierwsza branża Animatorzy, później kelnerzy/sprzątanie. Projekt OpenProject `zespol` (#865–#874);
  zadania #856–#863 z agencja-animatorska zamknięte jako przeniesione, feedback Magdy #297 zamknięty.
- Repo git: backend z dema (commit f3ebaab), MIT, README; Inertia + React + shadcn, Pulpit w React (861a63f, 59e0742).
### Zadziałało
- Kopiowanie wzorca z Kalendarza 1:1 (package-lock, vite, shadcn) — `npm ci` bez niespodzianek.
- Migracja jednego ekranu przy zachowaniu HTMX — 12/12 testów bez zmian w testach.
### Nie zadziałało
- Layout `inertia.html` → pusty ekran (przesłaniał szablon pakietu); zmienione na `panel.html`.
- Smoke testy bez `.env` (DEBUG=False → brak manifestu static).
### Następne kroki
- Sesja skończyła się na szkielecie: słownik branży (#866) nierozpoczęty, Docker z dema nieprzerobiony,
  repo nie wypchnięte na GitHub (czeka na decyzję o publikacji).
