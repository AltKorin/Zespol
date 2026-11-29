import { Link } from "@inertiajs/react";
import Layout from "@/components/Layout";
import { Usun } from "@/components/Usun";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const kiedy = (iso: string) => new Date(iso).toLocaleString("pl-PL", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

export default function Dostepnosc({ wpisy }: { wpisy: { id: number; od: string; do: string; rodzaj: string; powod: string; minione: boolean }[] }) {
  return (
    <Layout>
      <div className="mx-auto max-w-xl space-y-4">
        <div className="flex items-end gap-3">
          <div className="mr-auto"><h1 className="text-2xl font-bold text-primary">Dostępność</h1><p className="text-sm text-muted-foreground">Kiedy Cię nie ma — koordynator nie zaproponuje Ci wtedy zlecenia.</p></div>
          <Button asChild><Link href="/moje/dostepnosc/nowa/">Dodaj</Link></Button>
        </div>
        <ul className="space-y-2">
          {wpisy.length === 0 && <li className="text-sm text-muted-foreground">Brak wpisów — jesteś dostępny(-a) zawsze.</li>}
          {wpisy.map((w) => (
            <li key={w.id} className={cn("rounded-lg border bg-card p-3 text-sm", w.minione && "text-muted-foreground")}>
              <div className="font-medium">{kiedy(w.od)} → {kiedy(w.do)}</div>
              <div>{w.rodzaj}{w.powod && ` · ${w.powod}`}</div>
              <div className="mt-1 flex gap-4">
                <Link href={`/moje/dostepnosc/${w.id}/zmien/`} className="text-primary underline">Zmień</Link>
                <Usun url={`/moje/dostepnosc/${w.id}/usun/`} przycisk={<button type="button" className="text-destructive underline">Usuń</button>} />
              </div>
            </li>
          ))}
        </ul>
      </div>
    </Layout>
  );
}
