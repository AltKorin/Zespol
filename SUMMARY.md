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

## Sesja 2026-11-29/30 (ciąg dalszy)
### Zrobiono
- #866 słownik branży; #867 ekrany koordynatora w React z kompletem dodaj/zmień/usuń; #868 telefon wykonawcy
  i logowanie w React (koniec HTMX/Alpine); #869 zapytania ze strony (API + ekran + zamiana na wydarzenie,
  formularz na animacje.sudomie.pl i chat_proxy w repo sudomie.pl); #870 Konto sudomie, no-reply, historia zmian;
  #871 instalacja demo; #874 audyt + docs-weryfikacja.md; #872 Docker (etap node, whitenoise, cron, tunel, demo
  jako drugi projekt compose), WDROZENIE.md, deploy.sh, backup.sh.
### Zadziałało
- Jedna `Lista` + jeden `Formularz` sterowane z Django — 8 rzeczy z kompletem CRUD bez osobnych ekranów.
- Reguły usuwania jako serwis (`usuwanie.py`): GET = skutek do okna, POST = usuń albo akcja zastępcza.
- Hypothesis znalazł realny błąd (NUL → DataError 500) w przyjmowaniu zapytań.
- Obraz Dockera zbudowany i sprawdzony lokalnie przed publikacją (healthcheck, https za proxy, statyczne, cron).
### Nie zadziałało
- Testy Playwright: selektor `button[type=submit]` trafiał w „Wyloguj”; nawigacja Inertii to pushState (bez `load`).
- `--unsafe-fixes` w ruff — sprawdzone diffem, zmieniło tylko importy i jedną nieużywaną zmienną.
### Następne kroki
- Publikacja czeka na decyzję Konrada (lista kroków w HANDOFF). Poza tym: ewentualne zgrupowanie menu koordynatora
  (11 pozycji zawija się na 2 linie), mapowanie źródła zapytania na przyjazną nazwę.

## Sesja 2026-11-30 (publikacja)
### Zrobiono
- GitHub AltKorin/Zespol (publiczne) + CI (testy z Postgresem, migracje, frontend, Docker) — zielone.
- LXC 115 (skrypt dla Konrada + skrypt dokończenia), produkcja i demo w Dockerze, tunele, konto właściciela, kopie.
- chat_proxy na GoDaddy z przekazywaniem zapytań; test e2e na produkcji udany.
- sudomie.pl: formularz na animacje, Zespół w produktach / stopkach / open-source / czacie (wypchnięte).
### Zadziałało
- Sekrety generowane na serwerze i przekazywane strumieniem ssh → ssh (token nigdy w czacie).
- Skrypt dokończenia idempotentny z ControlMaster (hasło raz) i ServerAlive (długa instalacja Dockera).
### Nie zadziałało
- Pierwszy skrypt LXC: „Connection closed” w trakcie cichej instalacji Dockera (brak keepalive).
- demo.zespol.sudomie.pl — brak certyfikatu (Universal SSL jeden poziom) → zespol-demo.sudomie.pl.
- chat_proxy → panel 403: Cloudflare 1010 na `Python-urllib` → własny User-Agent.
- Konto: commit cudzych zmian i push zablokowane przez klasyfikator (słusznie) — produkt zespol czeka.
- Pusty crontab: `grep -v` bez dopasowań + `set -e` w podpowłoce zjadło wpis — `|| true`.
### Następne kroki
- Konrad: rezerwacja DHCP dla LXC 115, decyzja o Koncie (zmiany sitemap), hasło no-reply do `.env`.

## Sesja 2026-11-30 (zabezpieczenia i przekazanie)
### Zrobiono
- Konto sudomie w Zespole (PR Konto#1, klient OIDC, firma Komorowski & Windorpski, ZESPOL_FIRMA) — logowanie sprawdzone.
- Poczta no-reply (hasło przeniesione z .env Konta skryptem serwer→serwer, mail testowy).
- Rezerwacje DHCP: 31 wpisów w routerze Zyxel EX3501-T0 (infra/dhcp-rezerwacje.md, hosts.yml z IP i MAC).
- #298: nowe hasło superusera dema animatorzy.sudomie.pl (tylko na serwerze), stare usunięte z dokumentów.
- #882: otwarte przekierowanie w logowaniu Kalendarza — test + poprawka, PR Kalendarz#9.
- Kolejka z agencja-animatorska przeniesiona do zespol (#886–#892) i infrastruktura (#893, #894); brief przekazania.
### Zadziałało
- Sekrety zawsze serwer→serwer (rura ssh | ssh do skryptu na serwerze docelowym), nigdy przez czat.
- Chronione `main` (Konto, Kalendarz): gałąź + PR + zielone testy, scala Konrad.
### Nie zadziałało
- Heredoc ze skryptem + dane w rurze do `python3 -` — heredoc zajmuje stdin (dane nie dochodzą); skrypt najpierw do pliku.
- GitGuardian na PR Kalendarz#9: stałe hasło testowe w nowym teście = „secret” → hasło losowe (`secrets.token_urlsafe`).
- Klasyfikator blokuje: commit cudzych zmian, scalanie własnego PR, skan sekretów na innych serwerach — słusznie.
### Następne kroki
- Kalendarz#9 do scalenia przez Konrada, potem wdrożenie kalendarz.sudomie.pl z `git archive` (nie samiswoi).
- Kolejny agent: brief `prompty/polecenia/zespol-kolejka-bez-decyzji.md`.

## Sesja 2026-11-30 (kolejka bez decyzji: #886, #887, #891, #892)
### Zrobiono
- #892: `data/zrodla.json` + `zrodlo_nazwa()` — „animacje.sudomie.pl” zamiast `zapytanie-animacje`.
- #887: `CheckIn.animator` (migracja addytywna, bez backfillu), jeden meldunek na (przydział, osobę) przez
  `UniqueConstraint` + `get_or_create`; Mój zespół „na miejscu 2 z 3” per osoba; karta wydarzenia: kto na miejscu.
- #886: `/kalendarz/?widok=tydzien&od=` — 7 kolumn × oś godzin, tory dla nakładających się (`queries.tydzien_bloki`
  z prawami w Hypothesis), przełącznik Miesiąc/Tydzień, na telefonie lista dni.
- #891: menu w natywnym `popover` — od xl główne w linii + „Więcej” (Zespoły, Umiejętności, Sprzęt, Wyloguj),
  poniżej xl „Menu”. Nagłówek 59 px przy 1440/1280/390 (było 133 px = 3 linie).
- Testy 76 → 86, CI zielone; commity 185458c, c29cef0, 1900bf5.
### Zadziałało
- Idempotencja meldunku w bazie (`UniqueConstraint`, w Postgresie NULL-e są różne, więc stare rekordy nie kolidują).
- Prawa bloków tygodnia (na osi, tory bez kolizji) jako `SimpleTestCase` + Hypothesis — bez bazy, szybkie.
- Bez obsługi popover lista menu po prostu stoi w linii (`@supports selector(:popover-open)`), bez polyfilla.
### Nie zadziałało
- Pierwsza wersja menu (tylko Umiejętności/Sprzęt pod „Ustawienia”) dalej łamała nagłówek przy 1440; potem
  „Wyloguj” spadał do drugiej linii o ~5 px — dopiero Zespoły + Wyloguj pod „Więcej” dały zapas.
- `seed_demo` bez `--flush` na zasianej bazie: duplikat klucza zapytania `demo-1` (HANDOFF poprawiony).
- SSH na `zespol-prod` z sesji agenta zablokowany przez klasyfikator — Konrad wdrożył jedną komendą `! ssh …`
  (backup + pull + deploy prod + demo); potem obchód demo z zewnątrz (Playwright) i zamknięcie zadań.
### Następne kroki
- #895 zrobione w tej samej sesji (niżej).

## Sesja 2026-11-30 (#895 okno meldunku)
### Zrobiono
- `Assignment.okno_meldunku()` + `MELDUNEK_PRZED_MIN` (env, domyślnie 120): `melduje()` poza oknem nic nie zapisuje
  i pokazuje komunikat; ten sam warunek dla przycisku (`mozna_meldowac`) i obecności na karcie koordynatora.
- Test negatywny: 2 dni przed, minutę za wcześnie, po końcu = brak meldunku; 119 min przed = jest. Testy 87/87.
### Zadziałało
- Jedna funkcja na modelu zamiast trzech kopii warunku „start − 2 h” (telefon, zapis, panel).
### Nie zadziałało
- Stare testy meldowały się 2 dni przed startem — przechodziły tylko dzięki luce; dostały `_za(minut)`.
- CI: Hypothesis znalazł w `tydzien_bloki` (#886) top + height = 100,01 % (osobne `round()`); lokalnie losowanie
  trafiło dobrze. Poprawka: height ≤ round(100 − top); przypadek z CI dopisany jako `@example`.
### Następne kroki
- Wdrożone przez Konrada (f609ee2); na demo ręczny POST meldunku przed oknem = 302 + komunikat, nic nie zapisane.
- Pułapka obchodu z zewnątrz: POST przez HTTPS bez `Origin`/`Referer` dostaje 403 CSRF — test „nic się nie
  zapisało” przechodził wtedy fałszywie; zawsze sprawdzać status odpowiedzi, nie tylko brak skutku.

## Sesja 2026-11-30 (#889 portal organizatora)
### Zrobiono
- Kierunek od Konrada: klienci = hotele, ośrodki, resorty w regionie (B2B, sezon, kilka osób po stronie hotelu).
- Spec `docs/portal-organizatora.md`. `OsobaOrganizatora` (wiele osób na klienta, klucz unieważniający),
  `Message.portal_author`, aplikacja `apps/portal` (sezon, wydarzenie z wiadomościami, zamów termin, logowanie linkiem).
- Panel: Osoby klientów `/kontakty/` (lista/dodaj/zmień/usuń + „Wyślij link”), mail do hotelu przy wiadomości
  „widzi też organizator”, mail na KONTAKT_EMAIL przy odpowiedzi hotelu. Demo: „Wejdź jako hotel — portal klienta”.
- Flaga `PORTAL_ORGANIZATORA` (domyślnie = DEMO). Testy 87 → 103 (prawa linku w Hypothesis, izolacja hoteli, CSRF/śmieci).
### Zadziałało
- Osoby portalu poza `User`: zero ryzyka, że hotel trafi do panelu albo telefonu; uprawnienia = jedno zapytanie po organizatorze.
- GET linku = przycisk, POST = logowanie — odporne na skanery linków w poczcie firmowej.
- Mutacja serwisu (cudze wydarzenia) wywraca test izolacji — test naprawdę pilnuje.
### Nie zadziałało
- Po wdrożeniu: „Wyślij link” na demo zgłosił wysłanie maila. SMTP jest tylko w .env produkcji, ale demo pozwala
  każdemu dodać osobę z dowolnym adresem → wymuszony backend konsolowy przy DEMO=True (niezależnie od env).
- Komunikat unikalności e-maila jako osobna migracja — scalone w jedną przed wdrożeniem (migracje nie były nigdzie puszczone).
### Następne kroki
- Wdrożone (kopia bazy przed migracjami), demo z blokadą poczty (f4b536e); Konrad włączył portal na produkcji
  (`PORTAL_ORGANIZATORA=True`). Sprawdzone z zewnątrz: /portal/logowanie/ 200, linki https (redirect_uri OIDC).
- #896 (pola 14 px w panelu), #897 (mail do hotelu o potwierdzeniu obsady).

## Sesja 2026-11-30 (zaproszenia i wykaz współpracy)
### Zrobiono
- Zasady współpracy (dwa dokumenty Claude Docs, #898) — Konrad: na razie niepotrzebne, odłożone.
- Zaproszenie do portalu zamiast suchego linku: treść zależy od tego, czy osoba już była w portalu.
- Organizatorzy jako wykaz współpracy: status „Współpraca” na górze (kluczowi, aktywni), kolumna „W portalu”,
  „Zaproś” z wypełnionym klientem. Testy 103 → 106.
### Zadziałało
- Mutacja (bez `distinct`) wywraca test wykazu: złączenie wydarzeń z osobami dublowało liczbę wydarzeń.
### Nie zadziałało
- „zapraszamy {nazwa}” — nazwa bez odmiany brzmi źle („zapraszamy Anna Nowak”) → „dostęp dla: {nazwa}”.
- Długi tekst w kolumnie „W portalu” łamał się na 5 linii, a „Zaproś do portalu” wypychał „Usuń” poza kartę → skrócone.
### Następne kroki
- Wdrożenie (bez migracji). Opcjonalnie: eksport wykazu do CSV, filtr „tylko współpracujący”.

## Sesja 2026-11-30 (pusta produkcja: umiejętności i puste listy)
### Zrobiono
- Konrad: na zespol.sudomie.pl „nie ma umiejętności do wyboru”. Przyczyna: umiejętności zasiewał tylko `seed_demo`.
- Migracja danych `teams.0003_umiejetnosci_ze_slownika` (słownik branży → Skill, get_or_create).
- Pusta lista wyboru w formularzach → „Jeszcze nic tu nie ma. Dodaj … →”; karta wydarzenia: podpowiedzi dla zespołów
  i osób (sprzęt już miał). Testy 106 → 108.
### Zadziałało
- Symulacja pustej produkcji lokalnie (usunięte zespoły, animatorzy, sprzęt) + Playwright, potem `seed_demo --flush`.
### Nie zadziałało
- Pierwsza symulacja: `Equipment.delete()` → ProtectedError (rezerwacje sprzętu) — najpierw `EquipmentBooking`.
### Następne kroki
- Wdrożenie (migracja danych, kopia bazy przed). Sprzęt startowy celowo nie — w słowniku go nie ma, nie zgadujemy.
