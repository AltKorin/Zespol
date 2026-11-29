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
  { href: "/zespoly/", nazwa: "Zespoły" },
  { href: "/organizatorzy/", nazwa: "Organizatorzy" },
  { href: "/rozliczenia/faktury/", nazwa: "Rozliczenia", aktywne: "/rozliczenia/" },
  { href: "/umiejetnosci/", nazwa: "Umiejętności" },
  { href: "/sprzet/", nazwa: "Sprzęt" },
];
const MENU_TELEFON = [
  { href: "/moje/", nazwa: "Zlecenia", aktywne: undefined as string | undefined },
  { href: "/moje/zespol/", nazwa: "Zespół", aktywne: undefined },
  { href: "/moje/dostepnosc/", nazwa: "Dostępność", aktywne: undefined },
];

function xsrf() {
  return decodeURIComponent(document.cookie.match(/(?:^|; )XSRF-TOKEN=([^;]*)/)?.[1] ?? "");
}

export default function Layout({ children, tytul }: { children: ReactNode; tytul?: string }) {
  const { props, url } = usePage<Wspolne>();
  const { marka, demo, uzytkownik, komunikaty, branza, nowe_zapytania } = props;
  const aktywny = (href: string) => (href === "/" || href === "/moje/" ? url.split("?")[0] === href || (href === "/moje/" && url.startsWith("/moje/zlecenia")) : url.startsWith(href));
  const menu = uzytkownik?.rola === "animator" ? MENU_TELEFON : MENU(branza.wykonawca.wielu);
  const klasa = (href: string) =>
    cn("rounded-md px-3 py-1.5 text-sm font-medium hover:bg-accent",
      aktywny(href) ? "bg-primary text-primary-foreground hover:bg-primary" : "text-foreground");
  return (
    <div className="min-h-screen">
      {demo && (
        <div className="bg-akcent px-4 py-2 text-center text-sm font-medium text-[#2a1208]">
          Wersja demonstracyjna: dane przykładowe, wracają do stanu początkowego co godzinę. Zmieniaj śmiało.
        </div>
      )}
      <header className="border-b bg-card">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <Link href={uzytkownik?.rola === "animator" ? "/moje/" : "/"} className="text-lg font-bold text-primary">{marka}</Link>
          <nav className="flex flex-wrap gap-1" aria-label="Menu główne">
            {menu.map((m) => (
              <Link key={m.href} href={m.href} className={klasa(m.aktywne ?? m.href)} aria-current={aktywny(m.aktywne ?? m.href) ? "page" : undefined}>
                {m.nazwa}{m.href === "/zapytania/" && nowe_zapytania > 0 && <span className="ml-1.5 rounded-full bg-akcent px-1.5 text-xs font-bold text-[#2a1208]" aria-label={`${nowe_zapytania} nowych`}>{nowe_zapytania}</span>}
              </Link>
            ))}
          </nav>
          {uzytkownik && (
            <form method="post" action="/wyloguj/" className="ml-auto flex items-center gap-3 text-sm text-muted-foreground">
              <span>{uzytkownik.nazwa}</span>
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
