import { Link, router } from "@inertiajs/react";
import { useState } from "react";
import Layout from "@/components/Layout";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { dzien, godz, wzgledny, zl } from "@/lib/format";
import type { Karta } from "./Moje";

type Props = {
  z: Karta & { organizator: string; notatka: string; uczestnicy: number | null; sprzet: string[] };
  meldunek: string | null; mozna_meldowac: boolean; raport: "zlozony" | "do_zlozenia" | null;
  wiadomosci: { kto: string; tresc: string; kiedy: string }[];
};

/** Meldunek z lokalizacją, jeśli telefon pozwoli; bez zgody albo po 8 s — meldunek bez współrzędnych (główna akcja działa zawsze). */
function zamelduj(id: number, ustaw: (v: boolean) => void) {
  ustaw(true);
  const wyslij = (dane: Record<string, number> = {}) => router.post(`/moje/zlecenia/${id}/jestem/`, dane, { onFinish: () => ustaw(false) });
  if (!("geolocation" in navigator)) return wyslij();
  navigator.geolocation.getCurrentPosition((p) => wyslij({ lat: p.coords.latitude, lng: p.coords.longitude }), () => wyslij(),
    { timeout: 8000, maximumAge: 300000 });
}

export default function Zlecenie({ z, meldunek, mozna_meldowac, raport, wiadomosci }: Props) {
  const [melduje, setMelduje] = useState(false);
  const [tresc, setTresc] = useState("");
  return (
    <Layout>
      <div className="mx-auto max-w-xl space-y-4">
        <Link href="/moje/" className="text-sm text-muted-foreground hover:underline">← Moje zlecenia</Link>
        <div>
          <h1 className="text-2xl font-bold text-primary">{z.tytul}</h1>
          <p className="text-muted-foreground"><span className="first-letter:uppercase">{dzien(z.start)}</span>, {godz(z.start)}–{godz(z.koniec)} · {z.rodzaj}</p>
        </div>
        {z.status === "proposed" && (
          <div className="grid grid-cols-2 gap-2">
            <Button className="h-12" onClick={() => router.post(`/moje/zlecenia/${z.id}/biore/`)}>Biorę</Button>
            <Button className="h-12" variant="outline" onClick={() => router.post(`/moje/zlecenia/${z.id}/nie-moge/`)}>Nie mogę</Button>
          </div>
        )}
        {mozna_meldowac && <Button className="h-12 w-full text-base" disabled={melduje} onClick={() => zamelduj(z.id, setMelduje)}>{melduje ? "Melduję…" : "Jestem na miejscu"}</Button>}
        {meldunek && <p role="status" className="rounded-md bg-primary/10 p-3 text-sm text-primary">Zameldowano {godz(meldunek)}.</p>}
        {raport === "do_zlozenia" && <Button asChild variant="outline" className="h-12 w-full border-akcent text-base"><Link href={`/moje/zlecenia/${z.id}/raport/`}>Wypełnij raport po wydarzeniu</Link></Button>}
        {raport === "zlozony" && <p className="rounded-md bg-secondary p-3 text-sm">Raport złożony — dziękujemy.</p>}
        <Card className="py-4"><CardContent className="px-4">
          <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm">
            <dt className="text-muted-foreground">Miejsce</dt>
            <dd>{z.miejsce ? <a className="text-primary underline" href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(z.miejsce)}`} rel="noopener" target="_blank">{z.miejsce}</a> : "—"}</dd>
            <dt className="text-muted-foreground">Klient</dt><dd>{z.organizator}</dd>
            {z.zespol && <><dt className="text-muted-foreground">Zespół</dt><dd>{z.zespol}</dd></>}
            {z.uczestnicy !== null && <><dt className="text-muted-foreground">Uczestnicy</dt><dd>{z.uczestnicy}</dd></>}
            {z.stawka !== null && <><dt className="text-muted-foreground">Stawka</dt><dd>{zl(z.stawka)}</dd></>}
            <dt className="text-muted-foreground">Sprzęt</dt><dd>{z.sprzet.join(", ") || "—"}</dd>
          </dl>
          {z.notatka && <p className="mt-3 rounded-md bg-secondary p-3 text-sm"><b>Od koordynatora:</b> {z.notatka}</p>}
        </CardContent></Card>
        <section className="space-y-2">
          <h2 className="font-semibold">Wiadomości zespołu</h2>
          {wiadomosci.map((m, i) => (
            <div key={i} className="rounded-md bg-secondary p-3 text-sm"><div className="text-xs text-muted-foreground"><b>{m.kto}</b> · {wzgledny(m.kiedy)}</div>{m.tresc}</div>
          ))}
          <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); if (tresc.trim()) router.post(`/moje/zlecenia/${z.id}/wiadomosc/`, { tresc }, { preserveScroll: true }); setTresc(""); }}>
            <input aria-label="Wiadomość do zespołu" value={tresc} onChange={(e) => setTresc(e.target.value)} maxLength={2000} enterKeyHint="send"
              className="h-11 min-w-0 flex-1 rounded-md border border-input bg-card px-3 text-sm" placeholder="Napisz do zespołu…" />
            <Button type="submit" className="h-11" disabled={!tresc.trim()}>Wyślij</Button>
          </form>
        </section>
      </div>
    </Layout>
  );
}
