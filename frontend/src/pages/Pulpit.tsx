import { router } from "@inertiajs/react";
import { useEffect } from "react";
import Layout from "@/components/Layout";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

type Wydarzenie = {
  id: number; tytul: string; rodzaj: string; miasto: string; start: string; koniec: string;
  status: string; status_nazwa: string; bez_obsady: boolean; organizator: string; obsada: string[];
};
type Sprawa = { kind: "alarm" | "warning"; title: string; meta: string; action_url: string };
type Kpi = {
  events_today: number; events_in_progress: number; events_evening: number; unstaffed_count: number;
  next_gap: string | null; unconfirmed_teams: string[]; to_invoice_amount: number; to_invoice_count: number;
  overdue_invoices_count: number;
};
type Wpis = { kto: string; inicjaly: string; co: string; kiedy: string };

const godz = (iso: string) => new Date(iso).toLocaleTimeString("pl-PL", { hour: "2-digit", minute: "2-digit" });
const zl = new Intl.NumberFormat("pl-PL", { style: "currency", currency: "PLN", maximumFractionDigits: 0 });
const temu = new Intl.RelativeTimeFormat("pl-PL", { numeric: "auto" });
function wzgledny(iso: string) {
  const min = Math.round((new Date(iso).getTime() - Date.now()) / 60000);
  if (Math.abs(min) < 60) return temu.format(min, "minute");
  if (Math.abs(min) < 60 * 24) return temu.format(Math.round(min / 60), "hour");
  return temu.format(Math.round(min / 1440), "day");
}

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

export default function Pulpit({ dzis, kpi, sprawy, aktywnosc }: { dzis: Wydarzenie[]; kpi: Kpi; sprawy: Sprawa[]; aktywnosc: Wpis[] }) {
  // „Wymaga Twojego ruchu” odświeża się samo co 30 s (tylko ten fragment danych)
  useEffect(() => {
    const t = setInterval(() => { if (!document.hidden) router.reload({ only: ["sprawy"] }); }, 30_000); // schowana karta nie odpytuje serwera
    return () => clearInterval(t);
  }, []);

  return (
    <Layout tytul="Pulpit">
      <div className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Kafel etykieta="Wydarzenia dziś" wartosc={kpi.events_today} opis={`${kpi.events_in_progress} w toku · ${kpi.events_evening} wieczorne`} />
        <Kafel etykieta="Bez obsady" wartosc={kpi.unstaffed_count} ton={kpi.unstaffed_count ? "alarm" : undefined}
          opis={kpi.next_gap ? `najbliższe ${wzgledny(kpi.next_gap)}` : "—"} />
        <Kafel etykieta="Bez potwierdzenia zespołu" wartosc={kpi.unconfirmed_teams.length} ton={kpi.unconfirmed_teams.length ? "uwaga" : undefined}
          opis={kpi.unconfirmed_teams.join(", ") || "—"} />
        <Kafel etykieta="Do rozliczenia" wartosc={zl.format(kpi.to_invoice_amount)}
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
                  <a href={`/wydarzenia/${e.id}/`} className="font-semibold text-primary hover:underline">{e.tytul}</a>
                  <div className="text-sm text-muted-foreground">{e.rodzaj} · {e.miasto}</div>
                  <div className="mt-1 flex flex-wrap gap-1">
                    {e.obsada.map((o) => <span key={o} className="rounded bg-secondary px-2 py-0.5 text-xs">{o}</span>)}
                    <span className="rounded border px-2 py-0.5 text-xs">{e.organizator}</span>
                  </div>
                </div>
                <span className={cn("h-fit shrink-0 rounded-full px-2 py-0.5 text-xs font-medium",
                  e.bez_obsady ? "bg-destructive/10 text-destructive" : "bg-secondary")}>{e.status_nazwa}</span>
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
                  <a href={s.action_url} className="text-sm font-semibold text-primary hover:underline">Otwórz</a>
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
