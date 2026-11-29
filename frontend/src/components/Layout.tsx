import { Link, usePage } from "@inertiajs/react";
import type { ReactNode } from "react";
import type { Wspolne } from "@/lib/typy";
import { cn } from "@/lib/utils";

// ekran: true = strona w React (Link Inertii), false = jeszcze szablon HTMX (zwykły link, pełne przeładowanie)
const MENU = [
  { href: "/", nazwa: "Pulpit", react: true },
  { href: "/kalendarz/", nazwa: "Kalendarz", react: false },
  { href: "/tablica/", nazwa: "Tablica przydziałów", react: false },
  { href: "/zespoly/", nazwa: "Zespoły i animatorzy", react: false },
  { href: "/organizatorzy/", nazwa: "Organizatorzy", react: false },
  { href: "/rozliczenia/faktury/", nazwa: "Rozliczenia", react: false },
];

function xsrf() {
  return decodeURIComponent(document.cookie.match(/(?:^|; )XSRF-TOKEN=([^;]*)/)?.[1] ?? "");
}

export default function Layout({ children, tytul }: { children: ReactNode; tytul?: string }) {
  const { props, url } = usePage<Wspolne>();
  const { marka, demo, uzytkownik, komunikaty } = props;
  const aktywny = (href: string) => (href === "/" ? url === "/" || url.startsWith("/?") : url.startsWith(href));
  const klasa = (href: string) =>
    cn("rounded-md px-3 py-1.5 text-sm font-medium hover:bg-accent",
      aktywny(href) ? "bg-primary text-primary-foreground hover:bg-primary" : "text-foreground");
  return (
    <div className="min-h-screen">
      {demo && (
        <div className="bg-akcent px-4 py-2 text-center text-sm font-medium text-[#2a1208]">
          Wersja demonstracyjna: dane przykładowe
        </div>
      )}
      <header className="border-b bg-card">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <Link href="/" className="text-lg font-bold text-primary">{marka}</Link>
          <nav className="flex flex-wrap gap-1" aria-label="Menu główne">
            {MENU.map((m) => m.react
              ? <Link key={m.href} href={m.href} className={klasa(m.href)}>{m.nazwa}</Link>
              : <a key={m.href} href={m.href} className={klasa(m.href)}>{m.nazwa}</a>)}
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
