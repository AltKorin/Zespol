import { Link } from "@inertiajs/react";
import { Etykieta } from "@/components/Etykieta";
import PortalLayout from "@/components/PortalLayout";
import { Button } from "@/components/ui/button";
import { dataKrotka, dzien, godz, wzgledny } from "@/lib/format";
import type { Ton } from "@/lib/typy";

export type WydarzenieHotelu = { id: number; tytul: string; rodzaj: string; start: string; koniec: string; miejsce: string;
  uczestnicy: number | null; status: string; ton: Ton };
type Zap = { id: number; termin: string | null; atrakcje: string[]; kiedy: string; status: string };

export default function PortalSezon({ obiekt, kto, nadchodzace, minione, zapytania }: {
  obiekt: string; kto: string; nadchodzace: WydarzenieHotelu[]; minione: WydarzenieHotelu[]; zapytania: Zap[];
}) {
  return (
    <PortalLayout obiekt={obiekt} kto={kto}>
      <div className="mb-5 flex flex-wrap items-center gap-3">
        <h1 className="mr-auto text-2xl font-bold text-primary">Wasze wydarzenia</h1>
        <Button asChild className="min-h-11"><Link href="/portal/zamow/">Zamów termin</Link></Button>
      </div>

      {zapytania.length > 0 && (
        <section aria-labelledby="zap" className="mb-6">
          <h2 id="zap" className="mb-2 text-sm font-semibold text-muted-foreground">Zapytania w toku</h2>
          <ul className="divide-y rounded-lg border bg-card">
            {zapytania.map((z) => (
              <li key={z.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 p-3 text-sm">
                <span className="font-medium">{z.termin ? dataKrotka(z.termin) : "termin do ustalenia"}</span>
                {z.atrakcje.length > 0 && <span className="text-muted-foreground">{z.atrakcje.join(", ")}</span>}
                <span className="ml-auto text-xs text-muted-foreground">{z.status} · wysłane {wzgledny(z.kiedy)}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section aria-labelledby="nad">
        <h2 id="nad" className="sr-only">Nadchodzące</h2>
        {nadchodzace.length === 0
          ? <p className="rounded-lg border bg-card p-4 text-sm text-muted-foreground">Nie ma zaplanowanych wydarzeń. Zamówcie termin — odezwiemy się z potwierdzeniem.</p>
          : <ul className="space-y-2">{nadchodzace.map((w) => <Karta key={w.id} w={w} />)}</ul>}
      </section>

      {minione.length > 0 && (
        <details className="mt-6">
          <summary className="cursor-pointer text-sm font-semibold text-muted-foreground">Minione ({minione.length})</summary>
          <ul className="mt-2 space-y-2">{minione.map((w) => <Karta key={w.id} w={w} />)}</ul>
        </details>
      )}
    </PortalLayout>
  );
}

function Karta({ w }: { w: WydarzenieHotelu }) {
  return (
    <li>
      <Link href={`/portal/wydarzenia/${w.id}/`} className="flex gap-3 rounded-lg border bg-card p-3 hover:bg-accent">
        <div className="w-16 shrink-0 text-sm">
          <div className="font-semibold first-letter:uppercase">{dzien(w.start)}</div>
          <div className="tabular-nums text-muted-foreground">{godz(w.start)}–{godz(w.koniec)}</div>
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-start gap-2">
            <span className="mr-auto font-semibold text-primary">{w.tytul}</span>
            <Etykieta ton={w.ton}>{w.status}</Etykieta>
          </div>
          <div className="text-sm text-muted-foreground">{[w.rodzaj, w.miejsce].filter(Boolean).join(" · ")}</div>
        </div>
      </Link>
    </li>
  );
}
