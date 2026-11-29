import { Link, router } from "@inertiajs/react";
import { useEffect } from "react";
import Layout from "@/components/Layout";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Etykieta, Obsada } from "@/components/Etykieta";
import { godz, wzgledny, zl } from "@/lib/format";
import type { Wydarzenie } from "@/lib/typy";
import { cn } from "@/lib/utils";

type Sprawa = { kind: "alarm" | "warning"; title: string; meta: string; action_url: string };
type Kpi = {
  events_today: number; events_in_progress: number; events_evening: number; unstaffed_count: number;
  next_gap: string | null; unconfirmed_teams: string[]; to_invoice_amount: number; to_invoice_count: number;
  overdue_invoices_count: number;
};
type Wpis = { kto: string; inicjaly: string; co: string; kiedy: string };

function Kafel({ etykieta, wartosc, opis, ton }: { etykieta: string; wartosc: string | number; opis: string; ton?: "alarm" | "uwaga" }) {
  return (
    <Card className={cn("gap-1 py-4", ton === "alarm" && "border-destructive/50", ton === "uwaga" && "border-ostrzezenie/50")}>
      <CardContent className="px-4">
        <div className="text-sm text-muted-foreground">{etykieta}</div>
        <div className={cn("text-3xl font-bold tabular-nums", ton === "alarm" ? "text-destructive" : ton === "uwaga" ? "text-ostrzezenie" : "text-primary")}>{wartosc}</div>
        <div className="text-sm text-muted-foreground">{opis}</div>
      </CardContent>
    </Card>
  );
}

const Pusto = () => <p className="px-4 py-3 text-sm text-muted-foreground">Nic tutaj</p>;

type NoweZap = { id: number; kto: string; termin: string | null; atrakcje: string };

export default function Pulpit({ dzis, kpi, sprawy, aktywnosc, nowe_zapytania_lista }: { dzis: Wydarzenie[]; kpi: Kpi; sprawy: Sprawa[]; aktywnosc: Wpis[]; nowe_zapytania_lista: NoweZap[] }) {
  // „Wymaga Twojego ruchu” odświeża się samo co 30 s (tylko ten fragment danych)
  useEffect(() => {
    const t = setInterval(() => { if (!document.hidden) router.reload({ only: ["sprawy"] }); }, 30_000); // schowana karta nie odpytuje serwera
    return () => clearInterval(t);
  }, []);

  return (
    <Layout tytul="Pulpit">
      {nowe_zapytania_lista.length > 0 && (
        <Link href="/zapytania/" className="mb-4 block rounded-lg border-2 border-akcent/70 bg-card p-4 hover:bg-accent">
          <div className="font-semibold text-primary">Nowe zapytania ze strony: {nowe_zapytania_lista.length}</div>
          <ul className="mt-1 text-sm text-muted-foreground">
            {nowe_zapytania_lista.map((z) => <li key={z.id}>{z.kto}{z.termin && ` · ${new Date(z.termin).toLocaleDateString("pl-PL")}`}{z.atrakcje && ` · ${z.atrakcje}`}</li>)}
          </ul>
        </Link>
      )}
      <div className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Kafel etykieta="Wydarzenia dziś" wartosc={kpi.events_today} opis={`${kpi.events_in_progress} w toku · ${kpi.events_evening} wieczorne`} />
        <Kafel etykieta="Bez obsady" wartosc={kpi.unstaffed_count} ton={kpi.unstaffed_count ? "alarm" : undefined}
          opis={kpi.next_gap ? `najbliższe ${wzgledny(kpi.next_gap)}` : "—"} />
        <Kafel etykieta="Bez potwierdzenia zespołu" wartosc={kpi.unconfirmed_teams.length} ton={kpi.unconfirmed_teams.length ? "uwaga" : undefined}
          opis={kpi.unconfirmed_teams.join(", ") || "—"} />
        <Kafel etykieta="Do rozliczenia" wartosc={zl(kpi.to_invoice_amount)}
          opis={`${kpi.to_invoice_count} wydarzeń · ${kpi.overdue_invoices_count} faktur po terminie`} />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="gap-0 py-0">
          <CardHeader className="border-b px-4 py-3"><CardTitle>Dzisiejszy przebieg</CardTitle></CardHeader>
          <ul>
            {dzis.length === 0 && <li><Pusto /></li>}
            {dzis.map((e) => (
              <li key={e.id} className={cn("flex gap-4 border-b px-4 py-3 last:border-0", e.bez_obsady && "bg-destructive/5")}>
                <div className="w-12 shrink-0 text-sm tabular-nums">
                  <div className="font-semibold">{godz(e.start)}</div>
                  <div className="text-muted-foreground">{godz(e.koniec)}</div>
                </div>
                <div className="min-w-0 flex-1">
                  <Link href={`/wydarzenia/${e.id}/`} className="font-semibold text-primary hover:underline">{e.tytul}</Link>
                  <div className="text-sm text-muted-foreground">{e.rodzaj} · {e.miasto}</div>
                  <div className="mt-1 flex flex-wrap gap-1">
                    <Obsada obsada={e.obsada} />
                    <span className="rounded border px-2 py-0.5 text-xs">{e.organizator}</span>
                  </div>
                </div>
                <Etykieta ton={e.ton}>{e.status_nazwa}</Etykieta>
              </li>
            ))}
          </ul>
        </Card>

        <div className="flex flex-col gap-4">
          <Card className="gap-0 py-0">
            <CardHeader className="border-b px-4 py-3">
              <CardTitle>Wymaga Twojego ruchu <span className="text-sm font-normal text-muted-foreground">· {sprawy.length} spraw, najpilniejsze na górze</span></CardTitle>
            </CardHeader>
            <ul>
              {sprawy.length === 0 && <li><Pusto /></li>}
              {sprawy.map((s, i) => (
                <li key={i} className="flex items-center gap-3 border-b px-4 py-3 last:border-0">
                  <span aria-hidden className={cn("size-2.5 shrink-0 rounded-full", s.kind === "alarm" ? "bg-destructive" : "bg-ostrzezenie")} />
                  <div className="min-w-0 flex-1">
                    <div className="font-medium">{s.title}</div>
                    <div className="text-sm text-muted-foreground">{s.meta}</div>
                  </div>
                  <Link href={s.action_url} className="text-sm font-semibold text-primary hover:underline">Otwórz</Link>
                </li>
              ))}
            </ul>
          </Card>
          <Card className="gap-0 py-0">
            <CardHeader className="border-b px-4 py-3"><CardTitle>Aktywność</CardTitle></CardHeader>
            <ul>
              {aktywnosc.length === 0 && <li><Pusto /></li>}
              {aktywnosc.map((a, i) => (
                <li key={i} className="flex items-center gap-3 border-b px-4 py-2.5 text-sm last:border-0">
                  <span className="grid size-7 shrink-0 place-items-center rounded-full bg-secondary text-xs font-semibold">{a.inicjaly}</span>
                  <span className="flex-1"><b>{a.kto}</b> {a.co}</span>
                  <time dateTime={a.kiedy} className="text-muted-foreground">{wzgledny(a.kiedy)}</time>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </Layout>
  );
}
