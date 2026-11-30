import { Link, router } from "@inertiajs/react";
import Layout from "@/components/Layout";
import { Button } from "@/components/ui/button";
import { godz } from "@/lib/format";
import type { Wydarzenie } from "@/lib/typy";
import { cn } from "@/lib/utils";
import { PrzelacznikWidoku, Wpis } from "./Kalendarz";

type Blok = Wydarzenie & { top: number; height: number; tor: number; torow: number };
type Dzien = { data: string; dzis: boolean; wydarzenia: Blok[] };
const GODZINA_REM = 3;

export default function KalendarzTydzien({ od, zespol, godziny, dni, teraz, poprzedni, nastepny, zespoly }: {
  od: string; zespol: string; godziny: [number, number]; dni: Dzien[]; teraz: number | null;
  poprzedni: string; nastepny: string; zespoly: { slug: string; nazwa: string; kolor: string }[];
}) {
  const [h0, h1] = godziny;
  const z = zespol ? { zespol } : {};
  const idz = (d: Record<string, string>) => router.get("/kalendarz/", { widok: "tydzien", od, ...z, ...d }, { preserveState: true });
  const fmt = (iso: string, o: Intl.DateTimeFormatOptions) => new Date(iso).toLocaleDateString("pl-PL", o);
  const wszystkie = dni.flatMap((d) => d.wydarzenia);
  const pierwszy = new Date(od);
  return (
    <Layout>
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-bold text-primary">
          {fmt(od, { day: "numeric", month: "short" })} – {fmt(dni[6].data, { day: "numeric", month: "short", year: "numeric" })}
        </h1>
        <span className="text-sm text-muted-foreground">{wszystkie.length} wydarzeń · {wszystkie.filter((e) => e.bez_obsady).length} bez obsady</span>
        <div className="ml-auto flex flex-wrap gap-2">
          <select aria-label="Zespół" value={zespol} onChange={(e) => idz({ zespol: e.target.value })} className="h-9 rounded-md border border-input bg-card px-2 text-sm">
            <option value="">Wszystkie zespoły</option>{zespoly.map((t) => <option key={t.slug} value={t.slug}>{t.nazwa}</option>)}
          </select>
          <PrzelacznikWidoku widok="tydzien" zespol={zespol} od={od} rok={pierwszy.getFullYear()} miesiac={pierwszy.getMonth() + 1} />
          <Button variant="outline" onClick={() => idz({ od: poprzedni })} aria-label="Poprzedni tydzień">←</Button>
          <Button variant="outline" onClick={() => router.get("/kalendarz/", { widok: "tydzien", ...z })}>Dziś</Button>
          <Button variant="outline" onClick={() => idz({ od: nastepny })} aria-label="Następny tydzień">→</Button>
          <Button asChild><Link href="/wydarzenia/nowe/">Dodaj</Link></Button>
        </div>
      </div>

      {/* telefon: lista dni tygodnia z wydarzeniami; od md: 7 kolumn × oś godzin */}
      <ol className="space-y-2 md:hidden">
        {dni.filter((d) => d.wydarzenia.length).map((d) => (
          <li key={d.data} className="rounded-lg border bg-card p-3">
            <div className="mb-1 text-sm font-semibold first-letter:uppercase">{fmt(d.data, { weekday: "long", day: "numeric", month: "long" })}</div>
            {d.wydarzenia.map((e) => <Wpis key={e.id} e={e} />)}
          </li>
        ))}
        {wszystkie.length === 0 && <li className="text-muted-foreground">W tym tygodniu nie ma wydarzeń.</li>}
      </ol>

      <div className="hidden overflow-hidden rounded-lg border bg-card md:block">
        <div className="grid grid-cols-[3rem_repeat(7,minmax(0,1fr))] bg-secondary text-center text-xs font-semibold">
          <div />
          {dni.map((d) => (
            <div key={d.data} className="py-2">
              {fmt(d.data, { weekday: "short" })}{" "}
              <span className={cn("tabular-nums", d.dzis && "inline-grid size-6 place-items-center rounded-full bg-primary text-primary-foreground")}>{new Date(d.data).getDate()}</span>
            </div>
          ))}
        </div>
        <div className="grid grid-cols-[3rem_repeat(7,minmax(0,1fr))] border-t" style={{ height: `${(h1 - h0) * GODZINA_REM}rem` }}>
          <div className="relative text-right text-[11px] tabular-nums text-muted-foreground" aria-hidden>
            {Array.from({ length: h1 - h0 }, (_, i) => (
              <span key={i} className="absolute right-1.5 -translate-y-1/2" style={{ top: `${(i / (h1 - h0)) * 100}%` }}>{i ? `${h0 + i}:00` : ""}</span>
            ))}
          </div>
          {dni.map((d) => (
            <div key={d.data} aria-label={fmt(d.data, { weekday: "long", day: "numeric", month: "long" })} role="group"
              className={cn("relative border-l", d.dzis && "bg-primary/5")}
              style={{ backgroundImage: "linear-gradient(to bottom, var(--border) 1px, transparent 1px)", backgroundSize: `100% ${GODZINA_REM}rem` }}>
              {d.wydarzenia.map((e) => <BlokWydarzenia key={e.id} e={e} />)}
              {d.dzis && teraz !== null && <div aria-hidden className="pointer-events-none absolute inset-x-0 z-10 border-t-2 border-akcent" style={{ top: `${teraz}%` }} />}
            </div>
          ))}
        </div>
      </div>
    </Layout>
  );
}

function BlokWydarzenia({ e }: { e: Blok }) {
  const kolor = e.obsada[0]?.kolor;
  return (
    <Link href={`/wydarzenia/${e.id}/`} title={`${godz(e.start)}–${godz(e.koniec)} · ${e.tytul} · ${e.organizator}`}
      className={cn("absolute overflow-hidden rounded border-l-4 px-1 py-0.5 text-[11px] leading-tight hover:z-20 hover:shadow-md",
        e.bez_obsady ? "border-l-destructive bg-destructive/10" : "bg-secondary")}
      style={{ top: `${e.top}%`, height: `${e.height}%`, left: `calc(${(e.tor / e.torow) * 100}% + 1px)`, width: `calc(${100 / e.torow}% - 2px)`,
        ...(!e.bez_obsady && kolor ? { borderLeftColor: kolor } : {}) }}>
      <span className="block tabular-nums font-semibold">{godz(e.start)}</span>
      <span className="block truncate">{e.tytul}</span>
      {e.bez_obsady && <span className="block text-destructive">bez obsady</span>}
    </Link>
  );
}
