import { Link, router } from "@inertiajs/react";
import Layout from "@/components/Layout";
import { Etykieta } from "@/components/Etykieta";
import { Usun } from "@/components/Usun";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { dataKrotka, zl } from "@/lib/format";
import type { Ton } from "@/lib/typy";
import { cn } from "@/lib/utils";

type Faktura = { id: number; numer: string; organizator: string; kwota: number; status: string; status_nazwa: string; po_terminie: number; termin: string | null; wydarzenia: { id: number; tytul: string }[] };
const TON: Record<string, Ton> = { waiting_report: "szary", to_issue: "uwaga", issued: "info", paid: "ok", cancelled: "szary" };

export function ZakladkiRozliczen({ aktywna }: { aktywna: "faktury" | "wyplaty" }) {
  return (
    <nav aria-label="Rozliczenia" className="mb-4 flex gap-1">
      {([["faktury", "Faktury", "/rozliczenia/faktury/"], ["wyplaty", "Wypłaty", "/rozliczenia/wyplaty/"]] as const).map(([id, nazwa, url]) => (
        <Link key={id} href={url} aria-current={aktywna === id ? "page" : undefined}
          className={cn("rounded-md px-3 py-1.5 text-sm font-medium", aktywna === id ? "bg-primary text-primary-foreground" : "hover:bg-accent")}>{nazwa}</Link>
      ))}
    </nav>
  );
}

export default function Faktury({ status, statusy, kpi, faktury }: {
  status: string; statusy: { wartosc: string; nazwa: string }[];
  kpi: { do_wystawienia: number; po_terminie: number; po_terminie_kwota: number; wyplaty_do_akceptacji: number; wplywy_miesiac: number };
  faktury: Faktura[];
}) {
  const akcja = (id: number, a: string) => router.post(`/rozliczenia/faktury/${id}/${a}/`, {}, { preserveScroll: true });
  return (
    <Layout tytul="Rozliczenia">
      <ZakladkiRozliczen aktywna="faktury" />
      <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {[["Do wystawienia", zl(kpi.do_wystawienia), ""], ["Po terminie", String(kpi.po_terminie), zl(kpi.po_terminie_kwota)],
          ["Wpływy w tym miesiącu", zl(kpi.wplywy_miesiac), ""], ["Wypłaty do zatwierdzenia", String(kpi.wyplaty_do_akceptacji), ""]].map(([e, w, o]) => (
          <Card key={e} className="py-4"><CardContent className="px-4"><div className="text-sm text-muted-foreground">{e}</div><div className="text-2xl font-bold text-primary">{w}</div>{o && <div className="text-sm text-muted-foreground">{o}</div>}</CardContent></Card>
        ))}
      </div>
      <div className="mb-3 flex flex-wrap items-center gap-3">
      <select aria-label="Status faktury" value={status} onChange={(e) => router.get("/rozliczenia/faktury/", e.target.value ? { status: e.target.value } : {}, { preserveState: true })}
        className="h-9 rounded-md border border-input bg-card px-2 text-sm">
        <option value="">Wszystkie statusy</option>{statusy.map((s) => <option key={s.wartosc} value={s.wartosc}>{s.nazwa}</option>)}
      </select>
      <Button asChild className="ml-auto"><Link href="/faktury/nowy/">Dodaj fakturę</Link></Button>
      </div>
      <Card className="gap-0 overflow-x-auto py-0">
        <table className="w-full text-sm">
          <thead className="bg-secondary text-left"><tr>{["Numer", "Organizator", "Wydarzenia", "Kwota netto", "Termin", "Status", ""].map((k) => <th key={k} scope="col" className="px-4 py-2 font-semibold">{k}</th>)}</tr></thead>
          <tbody>
            {faktury.length === 0 && <tr><td colSpan={7} className="p-6 text-muted-foreground">Brak faktur.</td></tr>}
            {faktury.map((f) => (
              <tr key={f.id} className="border-t">
                <td className="px-4 py-2.5 font-medium">{f.numer}</td>
                <td className="px-4 py-2.5">{f.organizator}</td>
                <td className="px-4 py-2.5">{f.wydarzenia.map((w) => <Link key={w.id} href={`/wydarzenia/${w.id}/`} className="block text-primary hover:underline">{w.tytul}</Link>)}</td>
                <td className="px-4 py-2.5 tabular-nums">{zl(f.kwota)}</td>
                <td className={cn("px-4 py-2.5", f.po_terminie > 0 && "font-semibold text-destructive")}>{f.termin ? dataKrotka(f.termin) : "—"}{f.po_terminie > 0 && ` (${f.po_terminie} dni po)`}</td>
                <td className="px-4 py-2.5"><Etykieta ton={TON[f.status] ?? "szary"}>{f.status_nazwa}</Etykieta></td>
                <td className="space-x-2 px-4 py-2.5 whitespace-nowrap">
                  {!["paid", "cancelled"].includes(f.status) && <>
                    <Link href={`/faktury/${f.id}/zmien/`} className="text-sm text-primary hover:underline">Zmień</Link>
                    <Usun url={`/faktury/${f.id}/usun/`} przycisk={<button type="button" className="text-sm text-destructive hover:underline">Anuluj…</button>} />
                  </>}
                  {f.status === "to_issue" && <Button size="sm" onClick={() => akcja(f.id, "wystaw")}>Wystaw</Button>}
                  {f.status === "issued" && <span className="flex gap-2">
                    <Button size="sm" onClick={() => akcja(f.id, "oplacona")}>Opłacona</Button>
                    <Button size="sm" variant="outline" onClick={() => akcja(f.id, "przypomnij")}>Przypomnij</Button>
                  </span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </Layout>
  );
}
