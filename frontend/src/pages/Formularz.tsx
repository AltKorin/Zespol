import { Link, router } from "@inertiajs/react";
import { useState, type FormEvent } from "react";
import Layout from "@/components/Layout";
import { Usun } from "@/components/Usun";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

type Pole = {
  nazwa: string; etykieta: string; typ: string; wymagane: boolean; pomoc: string;
  wartosc: string | string[] | boolean; opcje: { wartosc: string; nazwa: string }[]; bledy: string[]; autocomplete: string;
  dodaj?: { url: string; etykieta: string } | null;  // pusta lista wyboru → link do dodania pierwszej pozycji
};

// :user-invalid — czerwona ramka dopiero po interakcji, nie od wejścia na stronę (MWG validate-input-after-interaction)
const KLASA = "w-full rounded-md border border-input bg-card px-3 py-2 text-sm shadow-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring user-invalid:border-destructive aria-[invalid=true]:border-destructive";
const TYP_INPUT: Record<string, string> = { tekst: "text", email: "email", liczba: "number", data: "date", data_czas: "datetime-local", color: "color", tel: "tel", password: "password" };
const INPUTMODE: Record<string, "decimal" | "tel" | "email" | undefined> = { liczba: "decimal", tel: "tel", email: "email" };

function Kontrolka({ p, wartosc, ustaw }: { p: Pole; wartosc: Pole["wartosc"]; ustaw: (v: Pole["wartosc"]) => void }) {
  const wspolne = { id: p.nazwa, name: p.nazwa, required: p.wymagane, "aria-invalid": p.bledy.length > 0 || undefined,
    "aria-describedby": p.bledy.length || p.pomoc ? `${p.nazwa}-opis` : undefined };
  if (p.typ === "tak_nie")
    return <input type="checkbox" {...wspolne} required={false} checked={Boolean(wartosc)} onChange={(e) => ustaw(e.target.checked)} className="size-5 accent-[var(--primary)]" />;
  if (p.typ === "tekst_dlugi")
    return <textarea {...wspolne} rows={4} value={String(wartosc)} onChange={(e) => ustaw(e.target.value)} className={KLASA} />;
  if (p.typ === "wybor" && p.opcje.length === 0 && p.dodaj) return <PustaLista p={p} />;
  if (p.typ === "wybor")
    return (
      <select {...wspolne} value={String(wartosc)} onChange={(e) => ustaw(e.target.value)} className={KLASA}>
        {!p.wymagane || !wartosc ? <option value="">— wybierz —</option> : null}
        {p.opcje.map((o) => <option key={o.wartosc} value={o.wartosc}>{o.nazwa}</option>)}
      </select>
    );
  if (p.typ === "wiele") {
    const wybrane = new Set(wartosc as string[]);
    return (
      <fieldset aria-describedby={wspolne["aria-describedby"]} className="flex flex-wrap gap-2">
        <legend className="sr-only">{p.etykieta}</legend>
        {p.opcje.length === 0 && <PustaLista p={p} />}
        {p.opcje.map((o) => (
          <label key={o.wartosc} className="flex cursor-pointer items-center gap-2 rounded-md border bg-card px-3 py-1.5 text-sm has-[:checked]:border-primary has-[:checked]:bg-primary/10">
            <input type="checkbox" checked={wybrane.has(o.wartosc)} className="accent-[var(--primary)]"
              onChange={(e) => { const n = new Set(wybrane); if (e.target.checked) n.add(o.wartosc); else n.delete(o.wartosc); ustaw([...n]); }} />
            {o.nazwa}
          </label>
        ))}
      </fieldset>
    );
  }
  return <input {...wspolne} type={TYP_INPUT[p.typ] ?? "text"} inputMode={INPUTMODE[p.typ]} step={p.typ === "liczba" ? "any" : undefined}
    autoComplete={p.typ === "password" ? "new-password" : p.autocomplete} value={String(wartosc)} onChange={(e) => ustaw(e.target.value)}
    className={p.typ === "color" ? "h-10 w-20 rounded-md border border-input bg-card p-1" : KLASA} />;
}

export default function Formularz({ tytul, pola, wroc, usun_url, bledy_ogolne }: {
  tytul: string; pola: Pole[]; wroc: string; usun_url: string | null; bledy_ogolne: string[];
}) {
  const [dane, setDane] = useState<Record<string, Pole["wartosc"]>>(() => Object.fromEntries(pola.map((p) => [p.nazwa, p.wartosc])));
  const [wysylam, setWysylam] = useState(false);
  const wyslij = (e: FormEvent) => {
    e.preventDefault();
    router.post(window.location.pathname + window.location.search, dane, { onStart: () => setWysylam(true), onFinish: () => setWysylam(false) });
  };
  return (
    <Layout tytul={tytul}>
      <Card className="max-w-2xl">
        <CardContent>
          <form onSubmit={wyslij} className="space-y-5">
            {bledy_ogolne.map((b) => <p key={b} role="alert" className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">{b}</p>)}
            {pola.map((p) => (
              <div key={p.nazwa} className="space-y-1.5">
                {p.typ === "tak_nie" ? (
                  <label className="flex items-center gap-3 text-sm font-medium first-letter:uppercase">
                    <Kontrolka p={p} wartosc={dane[p.nazwa]} ustaw={(v) => setDane((d) => ({ ...d, [p.nazwa]: v }))} />{p.etykieta}
                  </label>
                ) : <>
                  {p.typ !== "wiele"
                    ? <label htmlFor={p.nazwa} className="block text-sm font-medium first-letter:uppercase">{p.etykieta}{p.wymagane && <span aria-hidden className="text-destructive"> *</span>}</label>
                    : <span className="block text-sm font-medium first-letter:uppercase">{p.etykieta}</span>}
                  <Kontrolka p={p} wartosc={dane[p.nazwa]} ustaw={(v) => setDane((d) => ({ ...d, [p.nazwa]: v }))} />
                </>}
                {(p.bledy.length > 0 || p.pomoc) && (
                  <p id={`${p.nazwa}-opis`} className={p.bledy.length ? "text-sm text-destructive" : "text-xs text-muted-foreground"}>
                    {p.bledy.length ? p.bledy.join(" ") : p.pomoc}
                  </p>
                )}
              </div>
            ))}
            <div className="flex flex-wrap items-center gap-3 border-t pt-5">
              <Button type="submit" disabled={wysylam}>{wysylam ? "Zapisuję…" : "Zapisz"}</Button>
              <Button variant="outline" asChild><Link href={wroc}>Anuluj</Link></Button>
              {usun_url && <span className="ml-auto"><Usun url={usun_url} przycisk={<Button type="button" variant="ghost" className="text-destructive">Usuń…</Button>} /></span>}
            </div>
          </form>
        </CardContent>
      </Card>
    </Layout>
  );
}

function PustaLista({ p }: { p: Pole }) {
  return (
    <p className="text-sm text-muted-foreground">
      Jeszcze nic tu nie ma.{p.dodaj && <> <Link href={p.dodaj.url} className="font-medium text-primary underline">{p.dodaj.etykieta} →</Link></>}
    </p>
  );
}

