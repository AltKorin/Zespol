import { Link, useForm } from "@inertiajs/react";
import { Etykieta } from "@/components/Etykieta";
import PortalLayout, { POLE_PORTALU } from "@/components/PortalLayout";
import { Button } from "@/components/ui/button";
import { dzien, godz, wzgledny } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { WydarzenieHotelu } from "./PortalSezon";

type Wiad = { id: number; kto: string; my: boolean; tresc: string; kiedy: string };

export default function PortalWydarzenie({ obiekt, kto, w, wiadomosci }: {
  obiekt: string; kto: string; w: WydarzenieHotelu & { uwagi: string }; wiadomosci: Wiad[];
}) {
  const form = useForm({ tresc: "" });
  return (
    <PortalLayout obiekt={obiekt} kto={kto}>
      <Link href="/portal/" className="text-sm text-muted-foreground hover:underline">← wszystkie wydarzenia</Link>
      <div className="mt-1 mb-4 flex flex-wrap items-start gap-2">
        <h1 className="mr-auto text-2xl font-bold text-primary">{w.tytul}</h1>
        <Etykieta ton={w.ton}>{w.status}</Etykieta>
      </div>
      <dl className="mb-6 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 rounded-lg border bg-card p-4 text-sm">
        <dt className="text-muted-foreground">Kiedy</dt><dd className="first-letter:uppercase">{dzien(w.start)}, {godz(w.start)}–{godz(w.koniec)}</dd>
        {w.rodzaj && <><dt className="text-muted-foreground">Co</dt><dd>{w.rodzaj}</dd></>}
        {w.miejsce && <><dt className="text-muted-foreground">Gdzie</dt><dd>{w.miejsce}</dd></>}
        {w.uczestnicy != null && <><dt className="text-muted-foreground">Uczestnicy</dt><dd>{w.uczestnicy}</dd></>}
        {w.uwagi && <><dt className="text-muted-foreground">Ustalenia</dt><dd className="whitespace-pre-line">{w.uwagi}</dd></>}
      </dl>

      <section aria-labelledby="rozmowa">
        <h2 id="rozmowa" className="mb-2 font-semibold">Wiadomości z koordynatorem</h2>
        <ol className="mb-4 space-y-2">
          {wiadomosci.length === 0 && <li className="text-sm text-muted-foreground">Jeszcze nie ma wiadomości.</li>}
          {wiadomosci.map((m) => (
            <li key={m.id} className={cn("max-w-[85%] rounded-lg p-3 text-sm", m.my ? "ml-auto bg-primary/10" : "border bg-card")}>
              <div className="mb-1 text-xs text-muted-foreground"><b>{m.kto}</b> · {wzgledny(m.kiedy)}</div>
              <p className="whitespace-pre-line">{m.tresc}</p>
            </li>
          ))}
        </ol>
        <form className="space-y-2" onSubmit={(e) => { e.preventDefault(); if (form.data.tresc.trim()) form.post(`/portal/wydarzenia/${w.id}/`, { onSuccess: () => form.reset() }); }}>
          <label htmlFor="tresc" className="block text-sm font-medium">Napisz do koordynatora</label>
          <textarea id="tresc" name="tresc" rows={3} maxLength={2000} required value={form.data.tresc}
            onChange={(e) => form.setData("tresc", e.target.value)} className={POLE_PORTALU} />
          <Button type="submit" className="min-h-11" disabled={form.processing}>Wyślij</Button>
        </form>
      </section>
    </PortalLayout>
  );
}
