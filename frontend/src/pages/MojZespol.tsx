import { Link } from "@inertiajs/react";
import Layout from "@/components/Layout";
import { godz } from "@/lib/format";
import type { Karta } from "./Moje";

export default function MojZespol({ dzis, czlonkowie }: { dzis: Karta | null; czlonkowie: { nazwa: string; telefon: string; lider: boolean; meldunek: string | null }[] }) {
  return (
    <Layout tytul="Mój zespół dziś">
      <div className="mx-auto max-w-xl space-y-4">
        {!dzis ? <p className="text-muted-foreground">Dziś nie masz zlecenia zespołowego.</p> : <>
          <Link href={`/moje/zlecenia/${dzis.id}/`} className="block rounded-lg border bg-card p-3">
            <div className="font-semibold text-primary">{dzis.tytul}</div>
            <div className="text-sm text-muted-foreground">{godz(dzis.start)}–{godz(dzis.koniec)} · {dzis.miejsce} · {dzis.zespol}</div>
            <div className="mt-1 text-sm">Na miejscu: {czlonkowie.filter((c) => c.meldunek).length} z {czlonkowie.length}</div>
          </Link>
          <ul className="divide-y rounded-lg border bg-card">
            {czlonkowie.map((c) => (
              <li key={c.nazwa} className="flex items-center gap-3 p-3">
                <span className="min-w-0">
                  <span className="font-medium">{c.nazwa}{c.lider && <span className="ml-2 text-xs text-muted-foreground">lider</span>}</span>
                  <span className={`block text-sm ${c.meldunek ? "text-primary" : "text-muted-foreground"}`}>{c.meldunek ? `na miejscu od ${godz(c.meldunek)}` : "jeszcze nie ma"}</span>
                </span>
                {c.telefon && <a className="ml-auto rounded-md border px-3 py-1.5 text-sm text-primary" href={`tel:${c.telefon}`}>Zadzwoń</a>}
              </li>
            ))}
          </ul>
        </>}
      </div>
    </Layout>
  );
}
