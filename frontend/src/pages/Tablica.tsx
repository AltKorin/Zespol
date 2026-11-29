import { Link, router } from "@inertiajs/react";
import { useState } from "react";
import Layout from "@/components/Layout";
import { Obsada } from "@/components/Etykieta";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { dzien, godz } from "@/lib/format";
import type { Wydarzenie } from "@/lib/typy";
import { cn } from "@/lib/utils";

type Blok = { id: number; tytul: string; lewo: number; szerokosc: number; status?: string; potwierdzony?: boolean };
type Props = {
  dzien: string; poprzedni: string; nastepny: string; dzis: string; godziny: [number, number]; teraz: number | null;
  tory: { zespol: string; kolor: string; bloki: Blok[] }[]; bez_obsady_os: Blok[];
  kolumny: { status: string; nazwa: string; wydarzenia: Wydarzenie[] }[]; zespoly: { id: number; nazwa: string }[];
};

export default function Tablica(p: Props) {
  const [widok, setWidok] = useState<"kolumny" | "os">("kolumny");
  const godzinySiatki = Array.from({ length: p.godziny[1] - p.godziny[0] + 1 }, (_, i) => p.godziny[0] + i);
  return (
    <Layout>
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <h1 className="mr-auto text-2xl font-bold text-primary">Tablica przydziałów</h1>
        {(["kolumny", "os"] as const).map((w) => (
          <button key={w} type="button" aria-pressed={widok === w} onClick={() => setWidok(w)}
            className={cn("rounded-md px-3 py-1.5 text-sm font-medium", widok === w ? "bg-primary text-primary-foreground" : "hover:bg-accent")}>
            {w === "kolumny" ? "Według statusu" : "Oś dnia"}
          </button>
        ))}
      </div>

      {widok === "kolumny" ? (
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          {p.kolumny.map((k) => (
            <section key={k.status} aria-label={k.nazwa} className="rounded-lg bg-secondary/60 p-2">
              <h2 className="mb-2 px-1 text-sm font-semibold">{k.nazwa} <span className="text-muted-foreground">· {k.wydarzenia.length}</span></h2>
              <ul className="space-y-2">
                {k.wydarzenia.map((e) => <Karta key={e.id} e={e} zespoly={p.zespoly} />)}
                {k.wydarzenia.length === 0 && <li className="px-1 text-sm text-muted-foreground">Pusto</li>}
              </ul>
            </section>
          ))}
        </div>
      ) : (
        <Card className="gap-3 p-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className="mr-auto font-semibold first-letter:uppercase">{dzien(p.dzien)}</span>
            <Button variant="outline" size="sm" onClick={() => router.get("/tablica/", { dzien: p.poprzedni }, { preserveState: true })} aria-label="Poprzedni dzień">←</Button>
            <Button variant="outline" size="sm" onClick={() => router.get("/tablica/", { dzien: p.dzis }, { preserveState: true })}>Dziś</Button>
            <Button variant="outline" size="sm" onClick={() => router.get("/tablica/", { dzien: p.nastepny }, { preserveState: true })} aria-label="Następny dzień">→</Button>
          </div>
          <div className="overflow-x-auto">
            <div className="min-w-[720px]">
              <div className="relative ml-32 h-5 text-xs text-muted-foreground">
                {godzinySiatki.map((g, i) => <span key={g} className="absolute -translate-x-1/2" style={{ left: `${(i / (godzinySiatki.length - 1)) * 100}%` }}>{g}:00</span>)}
              </div>
              {[...p.tory.map((t) => ({ nazwa: t.zespol, kolor: t.kolor, bloki: t.bloki })), { nazwa: "Bez obsady", kolor: "var(--destructive)", bloki: p.bez_obsady_os }].map((t) => (
                <div key={t.nazwa} className="flex items-center border-t py-1.5">
                  <div className="flex w-32 shrink-0 items-center gap-2 truncate text-sm font-medium"><span aria-hidden className="size-2.5 rounded-full" style={{ background: t.kolor }} />{t.nazwa}</div>
                  <div className="relative h-9 flex-1 rounded bg-secondary/50">
                    {p.teraz !== null && <span aria-hidden className="absolute inset-y-0 w-0.5 bg-akcent" style={{ left: `${p.teraz}%` }} />}
                    {t.bloki.map((b) => (
                      <Link key={`${t.nazwa}-${b.id}`} href={`/wydarzenia/${b.id}/`} title={b.tytul}
                        className={cn("absolute inset-y-1 truncate rounded px-1.5 text-xs leading-7 text-white hover:opacity-90", b.potwierdzony === false && "opacity-60")}
                        style={{ left: `${b.lewo}%`, width: `${b.szerokosc}%`, background: t.kolor }}>{b.tytul}</Link>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
          <p className="text-xs text-muted-foreground">Bladszy blok = propozycja bez potwierdzenia.</p>
        </Card>
      )}
    </Layout>
  );
}

function Karta({ e, zespoly }: { e: Wydarzenie; zespoly: { id: number; nazwa: string }[] }) {
  const [zespol, setZespol] = useState("");
  return (
    <li className={cn("rounded-md border bg-card p-2.5 text-sm", e.bez_obsady && "border-destructive/40")}>
      <Link href={`/wydarzenia/${e.id}/`} className="font-semibold text-primary hover:underline">{e.tytul}</Link>
      <div className="text-xs text-muted-foreground first-letter:uppercase">{dzien(e.start)} {godz(e.start)} · {e.miasto || "—"} · obsada {e.obsadzone}/{e.wymagane}</div>
      <div className="mt-1 flex flex-wrap gap-1"><Obsada obsada={e.obsada} /></div>
      {e.bez_obsady && (
        <form className="mt-2 flex gap-1" onSubmit={(ev) => { ev.preventDefault(); if (zespol) router.post(`/wydarzenia/${e.id}/zaproponuj/`, { team_id: zespol, wroc: "/tablica/" }, { preserveScroll: true }); }}>
          <select aria-label="Zaproponuj zespół" value={zespol} onChange={(ev) => setZespol(ev.target.value)} className="h-8 min-w-0 flex-1 rounded-md border border-input bg-card px-1 text-xs">
            <option value="">Zespół…</option>{zespoly.map((z) => <option key={z.id} value={z.id}>{z.nazwa}</option>)}
          </select>
          <Button type="submit" size="sm" variant="outline" disabled={!zespol}>Zaproponuj</Button>
        </form>
      )}
    </li>
  );
}
