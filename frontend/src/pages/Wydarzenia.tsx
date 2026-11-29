import { Link, router, usePage } from "@inertiajs/react";
import { useState } from "react";
import Layout from "@/components/Layout";
import { Etykieta, Obsada } from "@/components/Etykieta";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { dzien, godz } from "@/lib/format";
import type { Wspolne, Wydarzenie } from "@/lib/typy";
import { cn } from "@/lib/utils";

const WIDOKI = [["nadchodzace", "Nadchodzące"], ["bez_obsady", "Bez obsady"], ["minione", "Minione"], ["odwolane", "Odwołane"]];

export default function Wydarzenia({ widok, q, wydarzenia }: { widok: string; q: string; wydarzenia: Wydarzenie[] }) {
  const { branza } = usePage<Wspolne>().props;
  const [szukaj, setSzukaj] = useState(q);
  const idz = (dane: Record<string, string>) => router.get("/wydarzenia/", { widok, ...(szukaj ? { q: szukaj } : {}), ...dane }, { preserveState: true });
  return (
    <Layout>
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <h1 className="mr-auto text-2xl font-bold text-primary first-letter:uppercase">{branza.zlecenie.wielu}</h1>
        <form role="search" onSubmit={(e) => { e.preventDefault(); idz({}); }}>
          <input type="search" aria-label="Szukaj po nazwie, organizatorze, mieście" placeholder="Szukaj…" value={szukaj}
            onChange={(e) => setSzukaj(e.target.value)} className="h-9 w-56 rounded-md border border-input bg-card px-3 text-sm" />
        </form>
        <Button asChild><Link href="/wydarzenia/nowe/">Dodaj {branza.zlecenie.jeden}</Link></Button>
      </div>
      <nav aria-label="Widok" className="mb-4 flex flex-wrap gap-1">
        {WIDOKI.map(([id, nazwa]) => (
          <button key={id} type="button" aria-current={widok === id ? "page" : undefined} onClick={() => idz({ widok: id })}
            className={cn("rounded-md px-3 py-1.5 text-sm font-medium", widok === id ? "bg-primary text-primary-foreground" : "hover:bg-accent")}>{nazwa}</button>
        ))}
      </nav>
      <Card className="gap-0 py-0">
        <ul>
          {wydarzenia.length === 0 && <li className="p-6 text-sm text-muted-foreground">Nic tutaj.</li>}
          {wydarzenia.map((e) => (
            <li key={e.id} className={cn("flex flex-wrap items-start gap-x-4 gap-y-1 border-b px-4 py-3 last:border-0", e.bez_obsady && "bg-destructive/5")}>
              <div className="w-28 shrink-0 text-sm">
                <div className="font-semibold first-letter:uppercase">{dzien(e.start)}</div>
                <div className="tabular-nums text-muted-foreground">{godz(e.start)}–{godz(e.koniec)}</div>
              </div>
              <div className="min-w-0 flex-1">
                <Link href={`/wydarzenia/${e.id}/`} className="font-semibold text-primary hover:underline">{e.tytul}</Link>
                <div className="text-sm text-muted-foreground">{e.rodzaj} · {e.miasto || "—"} · {e.organizator}</div>
                <div className="mt-1 flex flex-wrap gap-1"><Obsada obsada={e.obsada} /></div>
              </div>
              <div className="flex flex-col items-end gap-1 text-xs text-muted-foreground">
                <Etykieta ton={e.ton}>{e.status_nazwa}</Etykieta>
                <span className="tabular-nums">obsada {e.obsadzone}/{e.wymagane}</span>
              </div>
            </li>
          ))}
        </ul>
      </Card>
    </Layout>
  );
}
