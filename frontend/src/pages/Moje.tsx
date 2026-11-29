import { Link, router } from "@inertiajs/react";
import Layout from "@/components/Layout";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { dzien, godz, wzgledny, zl } from "@/lib/format";
import { cn } from "@/lib/utils";

export type Karta = { id: number; tytul: string; rodzaj: string; start: string; koniec: string; miejsce: string; zespol: string | null;
  status: string; status_nazwa: string; odpowiedz_do: string; stawka: number | null };

const ZAKLADKI = [["dzis", "Dziś"], ["tydzien", "7 dni"], ["historia", "Historia"]];

function Wiersz({ k }: { k: Karta }) {
  return (
    <Link href={`/moje/zlecenia/${k.id}/`} className="block rounded-lg border bg-card p-3 hover:bg-accent">
      <div className="flex items-start gap-2">
        <span className="font-semibold text-primary">{k.tytul}</span>
        <span className={cn("ml-auto shrink-0 rounded-full px-2 py-0.5 text-xs", k.status === "accepted" ? "bg-primary/10 text-primary" : "bg-secondary")}>{k.status_nazwa}</span>
      </div>
      <div className="text-sm text-muted-foreground"><span className="first-letter:uppercase">{dzien(k.start)}</span> {godz(k.start)}–{godz(k.koniec)} · {k.miejsce || "—"}</div>
      {k.zespol && <div className="text-sm text-muted-foreground">Zespół: {k.zespol}</div>}
    </Link>
  );
}

export default function Moje({ tab, trwa, propozycje, zlecenia, zalegle_raporty, miesiac }: {
  tab: string; trwa: Karta | null; propozycje: Karta[]; zlecenia: Karta[]; zalegle_raporty: Karta[];
  miesiac: { zarobek: number; zlecen: number; rozliczone: number };
}) {
  return (
    <Layout>
      <div className="mx-auto max-w-xl space-y-5">
        {trwa && (
          <Card className="border-primary bg-primary/5 py-4"><CardContent className="space-y-2 px-4">
            <div className="text-sm font-semibold text-primary">Teraz trwa</div>
            <Wiersz k={trwa} />
          </CardContent></Card>
        )}
        {propozycje.length > 0 && (
          <section aria-labelledby="propozycje" className="space-y-2">
            <h2 id="propozycje" className="text-lg font-bold text-primary">Nowe propozycje · {propozycje.length}</h2>
            {propozycje.map((k) => (
              <div key={k.id} className="space-y-2 rounded-lg border-2 border-akcent/60 bg-card p-3">
                <Wiersz k={k} />
                <p className="text-sm text-muted-foreground">Odpowiedz {wzgledny(k.odpowiedz_do)}{k.stawka ? ` · stawka ${zl(k.stawka)}` : ""}</p>
                <div className="grid grid-cols-2 gap-2">
                  <Button className="h-11" onClick={() => router.post(`/moje/zlecenia/${k.id}/biore/`)}>Biorę</Button>
                  <Button className="h-11" variant="outline" onClick={() => router.post(`/moje/zlecenia/${k.id}/nie-moge/`)}>Nie mogę</Button>
                </div>
              </div>
            ))}
          </section>
        )}
        {zalegle_raporty.length > 0 && (
          <section className="rounded-lg border border-destructive/40 bg-destructive/5 p-3">
            <h2 className="mb-2 font-semibold text-destructive">Czeka na Twój raport</h2>
            <ul className="space-y-1">{zalegle_raporty.map((k) => <li key={k.id}><Link href={`/moje/zlecenia/${k.id}/raport/`} className="text-primary underline">{k.tytul}</Link></li>)}</ul>
          </section>
        )}
        <section className="space-y-2">
          <nav aria-label="Zakres" className="flex gap-1">
            {ZAKLADKI.map(([id, nazwa]) => (
              <Link key={id} href={`/moje/?tab=${id}`} preserveState aria-current={tab === id ? "page" : undefined}
                className={cn("rounded-md px-3 py-2 text-sm font-medium", tab === id ? "bg-primary text-primary-foreground" : "hover:bg-accent")}>{nazwa}</Link>
            ))}
          </nav>
          {zlecenia.length === 0 ? <p className="py-6 text-center text-sm text-muted-foreground">Brak zleceń w tym widoku.</p> : zlecenia.map((k) => <Wiersz key={k.id} k={k} />)}
        </section>
        <p className="text-center text-sm text-muted-foreground">W tym miesiącu: {miesiac.zlecen} zleceń · {zl(miesiac.zarobek)} · rozliczone {miesiac.rozliczone}</p>
      </div>
    </Layout>
  );
}
