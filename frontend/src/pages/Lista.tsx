import { Link, router } from "@inertiajs/react";
import { Fragment, useState } from "react";
import Layout from "@/components/Layout";
import { Usun } from "@/components/Usun";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { cn } from "@/lib/utils";

type Komorka = string | { tekst: string; kolor: string };
type Akcja = { etykieta: string; url: string; get?: boolean };  // get = zwykły link (np. formularz z wypełnionym polem)
type Wiersz = { id: number; komorki: Komorka[]; wyciszony: boolean; zmien_url: string; usun_url: string; akcje?: Akcja[] };

const tekst = (k: Komorka) => (typeof k === "string" ? k : k.tekst);

/** Lista rzeczy klienta: zawsze z dodaj / zmień / usuń (CLAUDE.md). Wyciszony = ukryty/uśpiony/wyłączony. */
export default function Lista({ tytul, opis, kolumny, wiersze, dodaj, q, linki = [] }: {
  tytul: string; opis: string; kolumny: string[]; wiersze: Wiersz[]; dodaj: { url: string; etykieta: string }; q: string;
  linki?: { href: string; etykieta: string }[];
}) {
  const [szukaj, setSzukaj] = useState(q);
  return (
    <Layout>
      <div className="mb-5 flex flex-wrap items-end gap-3">
        <div className="mr-auto">
          <h1 className="text-2xl font-bold text-primary">{tytul}</h1>
          <p className="text-sm text-muted-foreground">{opis}</p>
          {linki.map((l) => <Link key={l.href} href={l.href} className="mt-1 mr-4 inline-block text-sm font-medium text-primary hover:underline">{l.etykieta}</Link>)}
        </div>
        <form role="search" onSubmit={(e) => { e.preventDefault(); router.get(window.location.pathname, szukaj ? { q: szukaj } : {}, { preserveState: true }); }}>
          <input type="search" aria-label={`Szukaj: ${tytul.toLowerCase()}`} placeholder="Szukaj…" value={szukaj} onChange={(e) => setSzukaj(e.target.value)}
            className="h-9 w-48 rounded-md border border-input bg-card px-3 text-sm" />
        </form>
        <Button asChild><Link href={dodaj.url}>{dodaj.etykieta}</Link></Button>
      </div>
      <Card className="gap-0 overflow-hidden py-0">
        {wiersze.length === 0 ? (
          <p className="p-6 text-sm text-muted-foreground">{q ? "Nic nie pasuje do wyszukiwania." : "Jeszcze nic tu nie ma — dodaj pierwszą pozycję."}</p>
        ) : (
          <>
          {/* telefon: karty z akcjami pod spodem; od md: tabela */}
          <ul className="divide-y md:hidden">
            {wiersze.map((w) => (
              <li key={w.id} className={cn("space-y-1 p-4 text-sm", w.wyciszony && "text-muted-foreground")}>
                <Link href={w.zmien_url} className="inline-flex items-center gap-2 font-semibold text-primary">
                  {typeof w.komorki[0] !== "string" && <span aria-hidden className="size-2.5 rounded-full" style={{ background: (w.komorki[0] as { kolor: string }).kolor }} />}
                  {tekst(w.komorki[0])}{w.wyciszony && <span className="text-xs font-normal">(ukryte)</span>}
                </Link>
                <dl className="grid grid-cols-[auto_1fr] gap-x-3 text-muted-foreground">
                  {w.komorki.slice(1).map((k, i) => <Fragment key={i}><dt>{kolumny[i + 1]}</dt><dd className="text-foreground">{tekst(k)}</dd></Fragment>)}
                </dl>
                <div className="flex flex-wrap gap-4 pt-1">
                  {w.akcje?.map((a) => a.get
                    ? <Link key={a.url} href={a.url} className="text-primary underline">{a.etykieta}</Link>
                    : <button key={a.url} type="button" className="text-primary underline" onClick={() => router.post(a.url)}>{a.etykieta}</button>)}
                  <Link href={w.zmien_url} className="text-primary underline">Zmień</Link>
                  <Usun url={w.usun_url} przycisk={<button type="button" className="text-destructive underline">Usuń</button>} />
                </div>
              </li>
            ))}
          </ul>
          <div className="relative hidden overflow-x-auto md:block">{/* relative: sr-only (absolute) w nagłówku inaczej rozpycha stronę na telefonie */}
            <table className="w-full text-sm">
              <thead className="bg-secondary text-left">
                <tr>{kolumny.map((k) => <th key={k} scope="col" className="px-4 py-2 font-semibold">{k}</th>)}<th className="w-px px-4 py-2"><span className="sr-only">Akcje</span></th></tr>
              </thead>
              <tbody>
                {wiersze.map((w) => (
                  <tr key={w.id} className={cn("border-t", w.wyciszony && "text-muted-foreground")}>
                    {w.komorki.map((k, i) => (
                      <td key={i} className="px-4 py-2.5">
                        {i === 0 ? (
                          <Link href={w.zmien_url} className="inline-flex items-center gap-2 font-medium text-primary hover:underline">
                            {typeof k !== "string" && <span aria-hidden className="size-2.5 rounded-full" style={{ background: k.kolor }} />}
                            {tekst(k)}{w.wyciszony && <span className="text-xs font-normal text-muted-foreground">(ukryte)</span>}
                          </Link>
                        ) : tekst(k)}
                      </td>
                    ))}
                    <td className="px-4 py-2.5 whitespace-nowrap">
                      {w.akcje?.map((a) => a.get
                        ? <Link key={a.url} href={a.url} className="mr-3 text-primary hover:underline">{a.etykieta}</Link>
                        : <button key={a.url} type="button" className="mr-3 text-primary hover:underline" onClick={() => router.post(a.url)}>{a.etykieta}</button>)}
                      <Link href={w.zmien_url} className="mr-3 text-primary hover:underline">Zmień</Link>
                      <Usun url={w.usun_url} przycisk={<button type="button" className="text-destructive hover:underline">Usuń</button>} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          </>
        )}
      </Card>
    </Layout>
  );
}
