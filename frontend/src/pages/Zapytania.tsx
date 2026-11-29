import { Link, router } from "@inertiajs/react";
import Layout from "@/components/Layout";
import { Etykieta } from "@/components/Etykieta";
import { Usun } from "@/components/Usun";
import { Button } from "@/components/ui/button";
import { dataKrotka, wzgledny } from "@/lib/format";
import { cn } from "@/lib/utils";

type Z = { id: number; kiedy: string; zrodlo: string; imie: string; email: string; telefon: string; obiekt: string; miejscowosc: string;
  termin: string | null; uczestnicy: number | null; atrakcje: string[]; wiadomosc: string; status: string; status_nazwa: string;
  wydarzenie_id: number | null; organizator: string | null };

const akcja = (id: number, a: string) => router.post(`/zapytania/${id}/${a}/`, {}, { preserveScroll: true });

export default function Zapytania({ widok, zapytania }: { widok: string; zapytania: Z[] }) {
  return (
    <Layout>
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <div className="mr-auto"><h1 className="text-2xl font-bold text-primary">Zapytania</h1>
          <p className="text-sm text-muted-foreground">Ze strony z ofertą. Odpowiedz klientowi, potem zamień zapytanie na wydarzenie.</p></div>
        <Button asChild variant="outline"><Link href="/zapytania/nowy/">Dodaj zapytanie (telefon, mail)</Link></Button>
        <nav aria-label="Widok" className="flex gap-1">
          {[["otwarte", "Do obsłużenia"], ["zamkniete", "Zamknięte"]].map(([id, n]) => (
            <Link key={id} href={`/zapytania/?widok=${id}`} aria-current={widok === id ? "page" : undefined}
              className={cn("rounded-md px-3 py-1.5 text-sm font-medium", widok === id ? "bg-primary text-primary-foreground" : "hover:bg-accent")}>{n}</Link>
          ))}
        </nav>
      </div>
      <ul className="space-y-3">
        {zapytania.length === 0 && <li className="rounded-lg border bg-card p-6 text-sm text-muted-foreground">{widok === "otwarte" ? "Wszystko obsłużone." : "Brak zamkniętych zapytań."}</li>}
        {zapytania.map((z) => (
          <li key={z.id} className={cn("rounded-lg border bg-card p-4", z.status === "nowe" && "border-akcent/70")}>
            <div className="flex flex-wrap items-start gap-2">
              <div className="mr-auto">
                <div className="font-semibold text-primary">{z.obiekt || z.imie}{z.miejscowosc && <span className="font-normal text-muted-foreground"> · {z.miejscowosc}</span>}</div>
                <div className="text-sm text-muted-foreground">{wzgledny(z.kiedy)}{z.zrodlo && ` · ${z.zrodlo}`}</div>
              </div>
              <Etykieta ton={z.status === "nowe" ? "uwaga" : z.status === "w_toku" ? "info" : z.status === "wydarzenie" ? "ok" : "szary"}>{z.status_nazwa}</Etykieta>
            </div>
            <dl className="mt-3 grid gap-x-4 gap-y-1 text-sm sm:grid-cols-[auto_1fr]">
              <dt className="text-muted-foreground">Termin</dt><dd>{z.termin ? dataKrotka(z.termin) : "do ustalenia"}{z.uczestnicy ? ` · ${z.uczestnicy} osób` : ""}</dd>
              <dt className="text-muted-foreground">Atrakcje</dt><dd>{z.atrakcje.join(", ") || "—"}</dd>
              <dt className="text-muted-foreground">Kontakt</dt>
              <dd>{z.imie} · <a className="text-primary underline" href={`mailto:${z.email}`}>{z.email}</a>{z.telefon && <> · <a className="text-primary underline" href={`tel:${z.telefon}`}>{z.telefon}</a></>}</dd>
            </dl>
            {z.wiadomosc && <p className="mt-2 whitespace-pre-line rounded-md bg-secondary p-3 text-sm">{z.wiadomosc}</p>}
            <div className="mt-3 flex flex-wrap items-center gap-2">
              {z.wydarzenie_id ? <Button asChild size="sm" variant="outline"><Link href={`/wydarzenia/${z.wydarzenie_id}/`}>Otwórz wydarzenie</Link></Button> : <>
                {["nowe", "w_toku"].includes(z.status) && <Button size="sm" onClick={() => akcja(z.id, "wydarzenie")}>Zamień na wydarzenie</Button>}
                {z.status === "nowe" && <Button size="sm" variant="outline" onClick={() => akcja(z.id, "w-toku")}>Odpisałem — w rozmowie</Button>}
                {["nowe", "w_toku"].includes(z.status) && <Button size="sm" variant="ghost" onClick={() => akcja(z.id, "odrzuc")}>Odrzuć</Button>}
                {z.status === "odrzucone" && <Button size="sm" variant="outline" onClick={() => akcja(z.id, "przywroc")}>Przywróć</Button>}
              </>}
              <Link href={`/zapytania/${z.id}/zmien/`} className="ml-auto text-sm text-primary hover:underline">Zmień</Link>
              <span><Usun url={`/zapytania/${z.id}/usun/`} przycisk={<button type="button" className="text-sm text-destructive hover:underline">Usuń</button>} /></span>
            </div>
          </li>
        ))}
      </ul>
    </Layout>
  );
}
