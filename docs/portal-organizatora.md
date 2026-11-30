---
tytul: Portal organizatora (klienta)
zadanie: "#889"
data: 2026-11-30
status: w budowie
---

# Portal organizatora

**Dla kogo:** hotele, ośrodki i resorty w regionie — stali klienci B2B, wiele wydarzeń w sezonie, po ich stronie
kilka osób (kierownik, recepcja, koordynator eventów), często sezonowych. Decyzja Konrada 2026-11-30.

## Zakres (wersja 1)
1. **Sezon w obiekcie** (`/portal/`): nadchodzące i minione wydarzenia z prostym statusem dla hotelu
   („W przygotowaniu”, „Potwierdzone · przyjedzie 2 animatorów”, „Odbyło się”, „Odwołane”). Bez imion i telefonów
   wykonawców (RODO, dane pracowników agencji). Plus zapytania w toku.
2. **Zamów termin** (`/portal/zamow/`): formularz z wpisanym obiektem → `zapytania.services.przyjmij()`
   (źródło `portal`) + od razu powiązane z organizatorem. Koordynator ma jedno miejsce pracy: Zapytania.
3. **Wiadomości przy wydarzeniu** (`/portal/wydarzenia/<id>/`): tylko `audience=all` („widzi też organizator”);
   hotel odpowiada → wiadomość z `Message.portal_author`. Nowa wiadomość koordynatora → mail do osób hotelu
   z „dostaje powiadomienia”; odpowiedź hotelu → mail na `KONTAKT_EMAIL`.
4. **Osoby klientów** w panelu koordynatora (`/kontakty/`): lista + dodaj + zmień + usuń, akcja „Wyślij link”.
   Dodanie osoby = od razu mail z linkiem. Usunięcie = natychmiast koniec dostępu.

Później, osobno: faktury do pobrania (#888), raport po wydarzeniu dla hotelu, sieci z kilkoma obiektami.

## Logowanie: link mailem, bez hasła
- `OsobaOrganizatora.klucz` (losowy). Link `/portal/wejdz/<token>/`, token = `signing.dumps({o, k})`, ważny
  `PORTAL_LINK_DNI` (7). Sesja `PORTAL_SESJA_DNI` (60) w zwykłej sesji Django (`session['portal']`), z `cycle_key()`.
- Każde żądanie portalu sprawdza: osoba istnieje i jej `klucz` = klucz z sesji. Usunięcie osoby albo „nowy link
  i wyloguj wszędzie” (zmiana klucza) odcina dostęp od razu.
- GET linku pokazuje przycisk „Zobacz wydarzenia” (POST loguje) — skanery linków w poczcie hoteli (Outlook Safe
  Links) otwierają GET i nie mogą „zużyć” logowania ani zalogować się za kogoś.
- „Wyślij mi nowy link” po e-mailu: zawsze ta sama odpowiedź (bez zdradzania, czy adres jest na liście), najwyżej
  jeden mail na osobę na `PORTAL_LINK_ODSTEP_MIN` (2), pole-pułapka na boty.
- Osoby portalu NIE są kontami Django (`User`): nie mają dostępu do panelu ani telefonu z definicji.
- Demo: przycisk „Wejdź jako hotel — portal klienta” (jak wejście koordynatora/animatora).

## Flaga
`PORTAL_ORGANIZATORA` (env), domyślnie = `DEMO`: na demo włączony, na produkcji wyłączony do decyzji Konrada.
Wyłączony = portal, `/kontakty/` i wysyłka linków zwracają 404.

## Prawa (testy `apps/portal/test_portal_laws.py`)
- `odczytaj_link(utworz_link(o)) == o` dla istniejącej osoby z niezmienionym kluczem.
- Zmieniony token, cudzy klucz, zmieniony klucz osoby albo przeterminowany link → `None`, nigdy wyjątek.
- Osoba widzi wyłącznie wydarzenia i zapytania swojego organizatora (cudze = 404).
