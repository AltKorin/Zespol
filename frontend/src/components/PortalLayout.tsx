import { Link, router, usePage } from "@inertiajs/react";
import type { ReactNode } from "react";
import type { Wspolne } from "@/lib/typy";
import { cn } from "@/lib/utils";

/** Portal klienta (hotel, ośrodek): bez menu panelu — jeden obiekt, jego wydarzenia, zamów termin. */
export default function PortalLayout({ obiekt, kto, children }: { obiekt: string; kto: string; children: ReactNode }) {
  const { marka, demo, komunikaty } = usePage<Wspolne>().props;
  return (
    <div className="min-h-screen">
      {demo && (
        <div className="bg-akcent px-4 py-2 text-center text-sm font-medium text-[#2a1208]">
          Wersja demonstracyjna portalu klienta: dane przykładowe, wracają do stanu początkowego co godzinę.
        </div>
      )}
      <header className="border-b bg-card">
        <div className="mx-auto flex max-w-3xl flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3">
          <Link href="/portal/" className="min-w-0">
            <span className="block text-xs text-muted-foreground">{marka}</span>
            <span className="block truncate text-lg font-bold text-primary">{obiekt}</span>
          </Link>
          <div className="ml-auto flex items-center gap-3 text-sm text-muted-foreground">
            <span className="hidden sm:inline">{kto}</span>
            <button type="button" onClick={() => router.post("/portal/wyloguj/")} className="rounded-md border bg-card px-3 py-1 text-foreground hover:bg-accent">Wyloguj</button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-3xl px-4 py-6">
        {komunikaty.map((k, i) => (
          <div key={i} role="status" className={cn("mb-4 rounded-md border px-4 py-3 text-sm",
            k.poziom === "error" ? "border-destructive/40 bg-destructive/10 text-destructive" : "border-primary/30 bg-secondary")}>
            {k.tekst}
          </div>
        ))}
        {children}
      </main>
    </div>
  );
}

/** Pola formularzy portalu: min. 16 px tekstu (iOS nie powiększa strony), 48 px wysokości (MWG „forms”). */
export const POLE_PORTALU = "block w-full min-h-12 rounded-md border border-input bg-card px-3 py-2 text-base focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring user-invalid:border-destructive";
