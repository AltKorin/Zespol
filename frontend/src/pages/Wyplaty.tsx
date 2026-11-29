import { Link, router } from "@inertiajs/react";
import Layout from "@/components/Layout";
import { Etykieta } from "@/components/Etykieta";
import { Usun } from "@/components/Usun";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { zl } from "@/lib/format";
import { ZakladkiRozliczen } from "./Faktury";

type Wyplata = { id: number; kto: string; miesiac: string; kwota: number; zlecen: number; status: string; status_nazwa: string; zatwierdzil: string };

export default function Wyplaty({ wyplaty }: { wyplaty: Wyplata[] }) {
  const akcja = (id: number, a: string) => router.post(`/rozliczenia/wyplaty/${id}/${a}/`, {}, { preserveScroll: true });
  return (
    <Layout tytul="Rozliczenia">
      <div className="flex flex-wrap items-start gap-3"><ZakladkiRozliczen aktywna="wyplaty" />
        <Button asChild className="ml-auto"><Link href="/wyplaty/nowy/">Dodaj wypłatę</Link></Button></div>
      <Card className="gap-0 overflow-x-auto py-0">
        <table className="w-full text-sm">
          <thead className="bg-secondary text-left"><tr>{["Komu", "Miesiąc", "Zleceń", "Kwota", "Status", ""].map((k) => <th key={k} scope="col" className="px-4 py-2 font-semibold">{k}</th>)}</tr></thead>
          <tbody>
            {wyplaty.length === 0 && <tr><td colSpan={6} className="p-6 text-muted-foreground">Brak wypłat.</td></tr>}
            {wyplaty.map((w) => (
              <tr key={w.id} className="border-t">
                <td className="px-4 py-2.5 font-medium">{w.kto}</td>
                <td className="px-4 py-2.5">{new Date(w.miesiac).toLocaleDateString("pl-PL", { month: "long", year: "numeric" })}</td>
                <td className="px-4 py-2.5 tabular-nums">{w.zlecen}</td>
                <td className="px-4 py-2.5 tabular-nums">{zl(w.kwota)}</td>
                <td className="px-4 py-2.5"><Etykieta ton={w.status === "paid" ? "ok" : w.status === "approved" ? "info" : "uwaga"}>{w.status_nazwa}</Etykieta>
                  {w.zatwierdzil && <span className="ml-2 text-xs text-muted-foreground">zatw. {w.zatwierdzil}</span>}</td>
                <td className="space-x-2 px-4 py-2.5 whitespace-nowrap">
                  {w.status === "to_approve" && <>
                    <Button size="sm" onClick={() => akcja(w.id, "zatwierdz")}>Zatwierdź</Button>
                    <Link href={`/wyplaty/${w.id}/zmien/`} className="text-sm text-primary hover:underline">Zmień</Link>
                    <Usun url={`/wyplaty/${w.id}/usun/`} przycisk={<button type="button" className="text-sm text-destructive hover:underline">Usuń</button>} />
                  </>}
                  {w.status === "approved" && <Button size="sm" variant="outline" onClick={() => akcja(w.id, "wyplacona")}>Wypłacone</Button>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </Layout>
  );
}
