# Weryfikacja — Zespół (Animatorzy)

Stan na 2026-11-30. Testy: `.venv/bin/python manage.py test` → 103/103 (prawa + Hypothesis, testy negatywne,
uprawnienia). Obchód w przeglądarce 1440, 1280 i 390 px: bez błędów JS i bez poziomego przewijania, nagłówek w jednej linii.

## Audyt: rzecz × lista / dodaj / zmień / usuń w panelu klienta

„Usuń” zawsze z oknem potwierdzenia i skutkiem z serwera (`apps/panel/usuwanie.py`). Rzeczy z historią rozliczeń
nie znikają — dostają akcję zastępczą (kolumna „Usuń”).

| Rzecz | Lista | Dodaj | Zmień | Usuń | Gdzie |
|---|---|---|---|---|---|
| Wydarzenie | ✓ | ✓ | ✓ (wszystkie pola) | ✓ / z raportem lub fakturą → **odwołaj** | Wydarzenia |
| Zapytanie (ze strony) | ✓ | ✓ ręcznie (telefon, mail) | ✓ | ✓ (wydarzenie z niego zostaje) | Zapytania |
| Organizator (klient) | ✓ + szukaj | ✓ | ✓ | ✓ / z wydarzeniami lub fakturami → **uśpij** | Organizatorzy |
| Osoba klienta (portal: recepcja, kierownik hotelu) | ✓ + szukaj | ✓ (+ mail z linkiem) | ✓ + „Wyślij link” | ✓ (od razu odcina dostęp; wiadomości zostają) | Organizatorzy → Osoby klientów |
| Wiadomość hotelu (portal) | ✓ w portalu i na karcie wydarzenia | ✓ | — (zapis rozmowy) | ✓ koordynator na karcie wydarzenia | Portal → wydarzenie |
| Zapytanie z portalu (hotel) | ✓ „Zapytania w toku” w portalu, Zapytania w panelu | ✓ „Zamów termin” | ✓ koordynator | ✓ koordynator | Portal / Zapytania |
| Zespół (też firma partnerska) | ✓ | ✓ | ✓ | ✓ / z historią zleceń → **ukryj** | Zespoły |
| Osoba — wykonawca / koordynator / właściciel | ✓ | ✓ (z hasłem startowym, rolą, zespołami) | ✓ | ✓ / z historią → **wyłącz konto**; nie siebie; koordynator nie rusza właściciela | Animatorzy |
| Umiejętność | ✓ | ✓ | ✓ | ✓ (skutek: od ilu osób/zespołów/wydarzeń zdejmie) | Umiejętności |
| Sprzęt | ✓ | ✓ | ✓ | ✓ / przypisany do wydarzeń → komunikat, co blokuje | Sprzęt |
| Przydział (obsada wydarzenia) | ✓ | ✓ zaproponuj zespół / osobę | ✓ stawka, potwierdź za nich, przypomnij | ✓ zdejmij z obsady | karta wydarzenia |
| Sprzęt na wydarzeniu | ✓ | ✓ | ✓ ilość (ten sam sprzęt ponownie) | ✓ zdejmij | karta wydarzenia |
| Wiadomość do obsady | ✓ | ✓ | — (zapis rozmowy jak SMS: usuń i napisz ponownie) | ✓ | karta wydarzenia |
| Faktura | ✓ + status | ✓ ręcznie (zwykle sama z raportu) | ✓ numer, kwota, VAT, daty | **anuluj** (nie kasujemy); opłaconej nie | Rozliczenia → Faktury |
| Wypłata | ✓ | ✓ ręcznie (zwykle sama co miesiąc) | ✓ przed zatwierdzeniem | ✓ przed zatwierdzeniem; potem zostaje | Rozliczenia → Wypłaty |
| Niedostępność (telefon wykonawcy) | ✓ | ✓ | ✓ | ✓ | Telefon → Dostępność |
| Raport po wydarzeniu (telefon) | ✓ na karcie wydarzenia | ✓ | ✓ (ponowne otwarcie formularza) | — (część rozliczenia; poprawia się treść) | Telefon → zlecenie |
| Meldunek na miejscu (telefon, per osoba) | ✓ karta wydarzenia („na miejscu 9:58” / „jeszcze nie ma”), telefon → Mój zespół | ✓ „Jestem na miejscu” (raz na osobę) | — | — | Telefon → zlecenie |

Brak dziur. Trzy świadome „—”: wiadomość (zapis rozmowy), raport (dokument rozliczeniowy, poprawialny) i meldunek
(zdarzenie z godziną i miejscem — dowód obecności, nie rzecz do edycji).

## Bezpieczeństwo — sprawdzone testem

- Panel koordynatora: animator dostaje 403 na każdym ekranie i akcji (`apps/panel/tests.py`).
- Telefon: cudze zlecenie i cudza niedostępność = 404; GET nie zmienia stanu (`apps/mobile/tests.py`).
- Meldunek: osoba spoza zespołu = 404; podwójny klik = jeden rekord (`UniqueConstraint(assignment, animator)`).
- Portal klienta (`apps/portal/tests.py`, prawa linku z Hypothesis): cudze wydarzenie = 404 (GET i POST), wiadomości
  wewnętrzne niewidoczne, usunięcie osoby / nowy klucz odcina otwartą sesję, GET linku nie loguje (skanery poczty),
  prośba o link: ta sama odpowiedź dla każdego adresu, limit 1 mail / 2 min, pole-pułapka; śmieci w treści bez 500;
  zmieniony / przeterminowany / cudzy token = brak dostępu; flaga wyłączona = 404.
- Kalendarz: zły `od` / `rok` (w tym 9999-12-31 — wcześniej OverflowError → 500) = bieżący tydzień / miesiąc.
- Przekierowania `next` / `wroc` tylko w obrębie serwisu.
- API zapytań: token (`hmac.compare_digest`), limit 20 kB, zły JSON = 400, pusty token = brak endpointu.
- Instalacja demo: reset i wejście jednym kliknięciem działają tylko przy `DEMO=True` (`apps/ops/tests_demo.py`).
- Audyt: historia zmian (simple-history) na wszystkich modelach z danymi biznesowymi, `LoginEvent` niemutowalny,
  `HistoryRequestMiddleware` po `AuthenticationMiddleware`.

## Luki z dema animatorzy.sudomie.pl naprawione w Zespole

1. Każdy zalogowany mógł przyjąć / odrzucić cudze zlecenie i złożyć raport do dowolnego wydarzenia.
2. Oś dnia i kalendarz liczyły godziny w UTC (bloki przesunięte o 1–2 h, wydarzenia po północy w złym dniu).
3. Minione wydarzenia z niepełną obsadą świeciły jako „bez obsady”.
4. Zły format daty / koniec przed początkiem w dostępności → błąd 500.
5. Aktywność na pulpicie pokazywała surowe kody (`confirmed`, `declined`).
6. Organizatorzy, zespoły, animatorzy, umiejętności, sprzęt — tylko listy, bez dodaj / zmień / usuń.

Demo na animatorzy.sudomie.pl celowo zostaje bez zmian (decyzja Konrada 2026-11-29).

## Kolory

Słownik Kolorów nr 193 (s. 124) — Light Porcelain Green · Naples Yellow · Grenadine Pink, te same wartości co
animacje.sudomie.pl (`sudomie.pl/docs/serwisy-kolory.md`), rozjaśnione pod panel. Spójność strona ↔ panel ważniejsza
niż nowe połączenie; książka sprawdzona przy doborze palety animacje.sudomie.pl.

## Modern Web Guidance

- `validate-input-after-interaction` — `:user-invalid` w formularzach, `required` natywnie.
- `autofill-sign-in-form` — logowanie: `autocomplete="username"` / `"current-password"`, bez autokorekty.
- `efficient-background-processing` (wniosek: prościej) — odświeżanie spraw na pulpicie wstrzymane na schowanej karcie.
- Atrybuty `autocomplete` / `inputmode` / `type="tel|email|date"` w formularzach panelu i na animacje.sudomie.pl.
- `navbar` — menu koordynatora: jedna nawigacja, przycisk + natywny `popover` (nie `<details>`), `aria-current="page"`;
  linki zostają w kolejności Tab (bez `role="menu"`).
- `content-first-noise-reduction` — nagłówek w jednej linii; rzadkie pozycje (zespoły, umiejętności, sprzęt, wyloguj)
  pod „Więcej”.
- `forms` (portal klienta): `type="email"` + `autocomplete="email"`, bez autokorekty, `enterkeyhint`; pola ≥ 16 px
  i 48 px (iOS bez powiększania), `:user-invalid`, `aria-invalid` + `aria-describedby` przy błędach, `<fieldset>` +
  `<legend>` dla atrakcji, pole-pułapka na boty, POST dla zmian, przycisk zablokowany dopiero w trakcie wysyłki.
- `autofill-sign-in-form` — logowanie hotelu jednym polem e-mail (bez hasła).
- `verify-email-ownership` — sprawdzony, NIE użyty: to origin trial (Limited availability); logowanie hotelu musi
  działać wszędzie, więc link mailem.
- `content-first-noise-reduction` (portal) — minione wydarzenia w `<details>`.
- `viewport-aware-dropdowns` / Popover i Anchor Positioning (Baseline Newly available) — `@supports
  selector(:popover-open)`: bez obsługi przycisk znika, lista stoi w linii; bez `anchor()` stały odstęp od góry.
