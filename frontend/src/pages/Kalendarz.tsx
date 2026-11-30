import { Link, router } from "@inertiajs/react";
import Layout from "@/components/Layout";
import { Button } from "@/components/ui/button";
import { godz } from "@/lib/format";
import type { Wydarzenie } from "@/lib/typy";
import { cn } from "@/lib/utils";

type Dzien = { data: string; w_miesiacu: boolean; dzis: boolean; wydarzenia: Wydarzenie[] };
const DNI = ["pon", "wt", "śr", "czw", "pt", "sob", "nd"];

export default function Kalendarz({ rok, miesiac, zespol, tygodnie, poprzedni, nastepny, zespoly }: {
  rok: number; miesiac: number; zespol: string; tygodnie: Dzien[][];
  poprzedni: { rok: number; miesiac: number }; nastepny: { rok: number; miesiac: number };
  zespoly: { slug: string; nazwa: string; kolor: string }[];
}) {
  const nazwa = new Date(rok, miesiac - 1, 1).toLocaleDateString("pl-PL", { month: "long", year: "numeric" });
  const idz = (d: Record<string, string | number>) => router.get("/kalendarz/", { rok, miesiac, ...(zespol ? { zespol } : {}), ...d }, { preserveState: true });
  const wszystkie = tygodnie.flat().filter((d) => d.w_miesiacu).flatMap((d) => d.wydarzenia);
  return (
    <Layout>
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-bold text-primary first-letter:uppercase">{nazwa}</h1>
        <span className="text-sm text-muted-foreground">{wszystkie.length} wydarzeń · {wszystkie.filter((e) => e.bez_obsady).length} bez obsady</span>
        <div className="ml-auto flex flex-wrap gap-2">
          <select aria-label="Zespół" value={zespol} onChange={(e) => idz({ zespol: e.target.value })} className="h-9 rounded-md border border-input bg-card px-2 text-sm">
            <option value="">Wszystkie zespoły</option>{zespoly.map((z) => <option key={z.slug} value={z.slug}>{z.nazwa}</option>)}
          </select>
          <PrzelacznikWidoku widok="miesiac" zespol={zespol} od={rok === new Date().getFullYear() && miesiac === new Date().getMonth() + 1 ? undefined : `${rok}-${String(miesiac).padStart(2, "0")}-01`} />
          <Button variant="outline" onClick={() => idz(poprzedni)} aria-label="Poprzedni miesiąc">←</Button>
          <Button variant="outline" onClick={() => router.get("/kalendarz/", zespol ? { zespol } : {})}>Dziś</Button>
          <Button variant="outline" onClick={() => idz(nastepny)} aria-label="Następny miesiąc">→</Button>
          <Button asChild><Link href="/wydarzenia/nowe/">Dodaj</Link></Button>
        </div>
      </div>
      {/* telefon: lista dni z wydarzeniami; od md: siatka miesiąca */}
      <ol className="space-y-2 md:hidden">
        {tygodnie.flat().filter((d) => d.w_miesiacu && d.wydarzenia.length).map((d) => (
          <li key={d.data} className="rounded-lg border bg-card p-3">
            <div className="mb-1 text-sm font-semibold first-letter:uppercase">{new Date(d.data).toLocaleDateString("pl-PL", { weekday: "long", day: "numeric", month: "long" })}</div>
            {d.wydarzenia.map((e) => <Wpis key={e.id} e={e} />)}
          </li>
        ))}
      </ol>
      <div className="hidden overflow-hidden rounded-lg border bg-card md:block">
        <div className="grid grid-cols-7 bg-secondary text-center text-xs font-semibold">{DNI.map((d) => <div key={d} className="py-2">{d}</div>)}</div>
        {tygodnie.map((t, i) => (
          <div key={i} className="grid grid-cols-7 border-t">
            {t.map((d) => (
              <div key={d.data} className={cn("min-h-28 border-l p-1.5 first:border-l-0", !d.w_miesiacu && "bg-background/60 text-muted-foreground")}>
                <div className={cn("mb-1 text-xs", d.dzis && "inline-grid size-6 place-items-center rounded-full bg-primary font-bold text-primary-foreground")}>{new Date(d.data).getDate()}</div>
                {d.wydarzenia.map((e) => <Wpis key={e.id} e={e} />)}
              </div>
            ))}
          </div>
        ))}
      </div>
    </Layout>
  );
}

/** Miesiąc / Tydzień — dwa linki (nawigacja, nie zakładki ARIA), bieżący oznaczony aria-current. */
export function PrzelacznikWidoku({ widok, zespol, od, rok, miesiac }: { widok: "miesiac" | "tydzien"; zespol: string; od?: string; rok?: number; miesiac?: number }) {
  const z = zespol ? { zespol } : {};
  const qs = (d: Record<string, string | number | undefined>) => {
    const p = new URLSearchParams(Object.entries({ ...d, ...z }).filter(([, v]) => v !== undefined).map(([k, v]) => [k, String(v)]));
    return `/kalendarz/${p.size ? `?${p}` : ""}`;
  };
  const opcje = [
    { id: "miesiac", nazwa: "Miesiąc", href: qs({ rok, miesiac }) },
    { id: "tydzien", nazwa: "Tydzień", href: qs({ widok: "tydzien", od }) },
  ];
  return (
    <nav aria-label="Widok kalendarza" className="inline-flex rounded-md border bg-card p-0.5">
      {opcje.map((o) => (
        <Link key={o.id} href={o.href} aria-current={o.id === widok ? "page" : undefined}
          className={cn("rounded px-3 py-1 text-sm font-medium", o.id === widok ? "bg-primary text-primary-foreground" : "hover:bg-accent")}>
          {o.nazwa}
        </Link>
      ))}
    </nav>
  );
}

export function Wpis({ e }: { e: Wydarzenie }) {
  const kolor = e.obsada[0]?.kolor;
  return (
    <Link href={`/wydarzenia/${e.id}/`} title={`${e.tytul} · ${e.organizator}`}
      className={cn("mb-1 block truncate rounded border-l-4 px-1.5 py-0.5 text-xs hover:bg-accent", e.bez_obsady ? "border-l-destructive bg-destructive/10" : "bg-secondary")}
      style={!e.bez_obsady && kolor ? { borderLeftColor: kolor } : undefined}>
      <span className="tabular-nums font-semibold">{godz(e.start)}</span> {e.tytul}
    </Link>
  );
}
