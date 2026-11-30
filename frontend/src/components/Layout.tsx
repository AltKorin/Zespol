import { Link, usePage } from "@inertiajs/react";
import type { ReactNode } from "react";
import type { Wspolne } from "@/lib/typy";
import { cn } from "@/lib/utils";

const MENU = (wykonawcy: string) => [
  { href: "/", nazwa: "Pulpit" },
  { href: "/zapytania/", nazwa: "Zapytania" },
  { href: "/wydarzenia/", nazwa: "Wydarzenia" },
  { href: "/kalendarz/", nazwa: "Kalendarz" },
  { href: "/tablica/", nazwa: "Tablica" },
  { href: "/osoby/", nazwa: wykonawcy.charAt(0).toUpperCase() + wykonawcy.slice(1) },
  { href: "/zespoly/", nazwa: "Zespoły", rzadkie: true },
  { href: "/organizatorzy/", nazwa: "Organizatorzy" },
  { href: "/rozliczenia/faktury/", nazwa: "Rozliczenia", aktywne: "/rozliczenia/" },
  { href: "/umiejetnosci/", nazwa: "Umiejętności", rzadkie: true },
  { href: "/sprzet/", nazwa: "Sprzęt", rzadkie: true },
];
type Pozycja = { href: string; nazwa: string; aktywne?: string; rzadkie?: boolean };
const MENU_TELEFON: Pozycja[] = [
  { href: "/moje/", nazwa: "Zlecenia" },
  { href: "/moje/zespol/", nazwa: "Zespół" },
  { href: "/moje/dostepnosc/", nazwa: "Dostępność" },
];

/** Klik w link z popovera zamyka go (Inertia nie przeładowuje strony, a link do bieżącej strony nie przemontuje menu). */
const zamknijPopover = (e: React.MouseEvent) => { e.currentTarget.closest<HTMLElement>("[popover]")?.hidePopover?.(); };

function xsrf() {
  return decodeURIComponent(document.cookie.match(/(?:^|; )XSRF-TOKEN=([^;]*)/)?.[1] ?? "");
}

export default function Layout({ children, tytul }: { children: ReactNode; tytul?: string }) {
  const { props, url } = usePage<Wspolne>();
  const { marka, demo, uzytkownik, komunikaty, branza, nowe_zapytania } = props;
  const aktywny = (href: string) => (href === "/" || href === "/moje/" ? url.split("?")[0] === href || (href === "/moje/" && url.startsWith("/moje/zlecenia")) : url.startsWith(href));
  const wykonawca = uzytkownik?.rola === "animator";
  const menu: Pozycja[] = wykonawca ? MENU_TELEFON : MENU(branza.wykonawca.wielu);
  const klasa = (href: string) =>
    cn("block rounded-md px-2.5 py-1.5 text-sm font-medium hover:bg-accent",
      aktywny(href) ? "bg-primary text-primary-foreground hover:bg-primary" : "text-foreground");
  const link = (m: Pozycja, wPopoverze = false) => (
    <li key={m.href}>
      <Link href={m.href} className={klasa(m.aktywne ?? m.href)} aria-current={aktywny(m.aktywne ?? m.href) ? "page" : undefined}
        onClick={wPopoverze ? zamknijPopover : undefined}>
        {m.nazwa}{m.href === "/zapytania/" && nowe_zapytania > 0 && <span className="ml-1.5 rounded-full bg-akcent px-1.5 text-xs font-bold text-[#2a1208]" aria-label={`${nowe_zapytania} nowych`}>{nowe_zapytania}</span>}
      </Link>
    </li>
  );
  const przycisk = "menu-przycisk rounded-md border px-2.5 py-1.5 text-sm font-medium hover:bg-accent";
  return (
    <div className="min-h-screen">
      {demo && (
        <div className="bg-akcent px-4 py-2 text-center text-sm font-medium text-[#2a1208]">
          Wersja demonstracyjna: dane przykładowe, wracają do stanu początkowego co godzinę. Zmieniaj śmiało.
        </div>
      )}
      <header className="border-b bg-card">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
          <Link href={uzytkownik?.rola === "animator" ? "/moje/" : "/"} className="text-lg font-bold text-primary">{marka}</Link>
          {wykonawca ? (
            <nav aria-label="Menu główne"><ul className="flex flex-wrap gap-1">{menu.map((m) => link(m))}</ul></nav>
          ) : <>
            {/* MWG „navbar”: przycisk + natywny popover (bez <details>). Szeroko: główne pozycje w linii, rzadkie
                pod „Więcej” (zespoły, umiejętności, sprzęt, wyloguj); wąsko: wszystko pod „Menu”. Bez obsługi popover lista po prostu stoi w linii.
                ponytail: próg xl zamiast pomiaru ResizeObserverem — pomiar, gdy menu zacznie zależeć od tłumaczeń. */}
            <nav aria-label="Menu główne" className="hidden xl:block">
              <ul className="flex items-center gap-1">
                {menu.filter((m) => !m.rzadkie).map((m) => link(m))}
                <li>
                  <button type="button" popoverTarget="menu-wiecej" aria-controls="menu-wiecej"
                    className={cn(przycisk, menu.some((m) => m.rzadkie && aktywny(m.href)) && "border-primary text-primary")}>
                    Więcej <span aria-hidden>▾</span>
                  </button>
                  <ul id="menu-wiecej" popover="auto" className="menu-pop">
                    {menu.filter((m) => m.rzadkie).map((m) => link(m, true))}
                    {uzytkownik && (
                      <li className="mt-1 border-t pt-1">
                        <form method="post" action="/wyloguj/">
                          <input type="hidden" name="csrfmiddlewaretoken" value={xsrf()} />
                          <button type="submit" className="block w-full rounded-md px-2.5 py-1.5 text-left text-sm font-medium hover:bg-accent">
                            Wyloguj <span className="font-normal text-muted-foreground">({uzytkownik.nazwa})</span>
                          </button>
                        </form>
                      </li>
                    )}
                  </ul>
                </li>
              </ul>
            </nav>
            <nav aria-label="Menu główne" className="xl:hidden">
              <button type="button" popoverTarget="menu-caly" aria-controls="menu-caly" className={przycisk}>
                <span aria-hidden>☰</span> Menu
              </button>
              <ul id="menu-caly" popover="auto" className="menu-pop">{menu.map((m) => link(m, true))}</ul>
            </nav>
          </>}
          {uzytkownik && (
            <form method="post" action="/wyloguj/" className={cn("ml-auto flex items-center gap-3 text-sm text-muted-foreground", !wykonawca && "xl:hidden")}>
              <span className="hidden sm:inline">{uzytkownik.nazwa}</span>
              <input type="hidden" name="csrfmiddlewaretoken" value={xsrf()} />
              <button type="submit" className="rounded-md border bg-card px-3 py-1 text-foreground hover:bg-accent">Wyloguj</button>
            </form>
          )}
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        {komunikaty.map((k, i) => (
          <div key={i} role="status" className={cn("mb-4 rounded-md border px-4 py-3 text-sm",
            k.poziom === "error" ? "border-destructive/40 bg-destructive/10 text-destructive" : "border-primary/30 bg-secondary")}>
            {k.tekst}
          </div>
        ))}
        {tytul && <h1 className="mb-5 text-2xl font-bold text-primary">{tytul}</h1>}
        {children}
      </main>
    </div>
  );
}
