import { Link, router, usePage } from "@inertiajs/react";
import { useState } from "react";
import Layout from "@/components/Layout";
import { Etykieta } from "@/components/Etykieta";
import { Usun } from "@/components/Usun";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { dzien, godz, wzgledny, zl } from "@/lib/format";
import type { Wspolne, Wydarzenie as W } from "@/lib/typy";

type Przydzial = { id: number; kto: string; kolor: string | null; status: string; status_nazwa: string; wsparcie: boolean; odpowiedz_do: string; przypomnienia: number; stawka: string;
  obecnosc: { kto: string; meldunek: string | null }[] | null };
type Opcja = { id: number; nazwa: string };
type Props = {
  w: W & { miejsce: string; uczestnicy: number | null; cena: number | null; notatka_organizatora: string; notatka_wewnetrzna: string; umiejetnosci: string[]; odwolane: boolean; zakonczone: boolean; organizator_id: number };
  przydzialy: Przydzial[]; do_wyboru: { zespoly: Opcja[]; osoby: Opcja[]; sprzet: Opcja[] };
  sprzet: { id: number; nazwa: string; ilosc: number }[];
  wiadomosci: { id: number; kto: string; tresc: string; kiedy: string; dla_wszystkich: boolean }[];
  raport: { zlozony: string | null; uczestnicy: number | null; dobrze: string; problemy: string; nastroj: number | null } | null;
};

const SELECT = "h-9 min-w-0 flex-1 rounded-md border border-input bg-card px-2 text-sm";
const post = (url: string, dane: Record<string, string | number | boolean> = {}) => router.post(url, dane, { preserveScroll: true });

export default function Wydarzenie({ w, przydzialy, do_wyboru, sprzet, wiadomosci, raport }: Props) {
  const { branza } = usePage<Wspolne>().props;
  const [zespol, setZespol] = useState("");
  const [osoba, setOsoba] = useState("");
  const [rzecz, setRzecz] = useState("");
  const [ile, setIle] = useState("1");
  const [tresc, setTresc] = useState("");
  const [dlaWszystkich, setDlaWszystkich] = useState(false);

  return (
    <Layout>
      <div className="mb-5 flex flex-wrap items-start gap-3">
        <div className="mr-auto">
          <Link href="/wydarzenia/" className="text-sm text-muted-foreground hover:underline">← {branza.zlecenie.wielu}</Link>
          <h1 className="text-2xl font-bold text-primary">{w.tytul}</h1>
          <p className="text-muted-foreground"><span className="first-letter:uppercase">{dzien(w.start)}</span>, {godz(w.start)}–{godz(w.koniec)} · {w.rodzaj}</p>
        </div>
        <Etykieta ton={w.ton}>{w.status_nazwa}</Etykieta>
        <Button variant="outline" asChild><Link href={`/wydarzenia/${w.id}/zmien/`}>Zmień</Link></Button>
        <Usun url={`/wydarzenia/${w.id}/usun/`} przycisk={<Button variant="ghost" className="text-destructive">Usuń…</Button>} />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="min-w-0 lg:col-span-1">
          <CardHeader><CardTitle>Szczegóły</CardTitle></CardHeader>
          <CardContent>
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm">
              <dt className="text-muted-foreground">Organizator</dt><dd><Link href={`/organizatorzy/${w.organizator_id}/zmien/`} className="text-primary hover:underline">{w.organizator}</Link></dd>
              <dt className="text-muted-foreground">Miejsce</dt><dd>{w.miejsce || "—"}</dd>
              <dt className="text-muted-foreground first-letter:uppercase">{branza.uczestnicy}</dt><dd>{w.uczestnicy ?? "—"}</dd>
              <dt className="text-muted-foreground">Obsada</dt><dd className="tabular-nums">{w.obsadzone} z {w.wymagane}</dd>
              <dt className="text-muted-foreground">Cena netto</dt><dd>{w.cena !== null ? zl(w.cena) : "—"}</dd>
              <dt className="text-muted-foreground">Umiejętności</dt><dd>{w.umiejetnosci.join(", ") || "—"}</dd>
            </dl>
            {w.notatka_organizatora && <p className="mt-4 rounded-md bg-secondary p-3 text-sm"><b>Dla obsady:</b> {w.notatka_organizatora}</p>}
            {w.notatka_wewnetrzna && <p className="mt-2 rounded-md border border-dashed p-3 text-sm"><b>Wewnętrzna:</b> {w.notatka_wewnetrzna}</p>}
          </CardContent>
        </Card>

        <Card className="min-w-0 lg:col-span-2">
          <CardHeader><CardTitle>Obsada</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <ul className="divide-y rounded-md border">
              {przydzialy.length === 0 && <li className="p-3 text-sm text-muted-foreground">Nikt jeszcze nie dostał propozycji.</li>}
              {przydzialy.map((p) => (
                <li key={p.id} className="flex flex-wrap items-center gap-3 p-3 text-sm">
                  {p.kolor && <span aria-hidden className="size-2.5 rounded-full" style={{ background: p.kolor }} />}
                  <span className="font-medium">{p.kto}{p.wsparcie && " · wsparcie"}</span>
                  <Etykieta ton={p.status === "accepted" ? "ok" : p.status === "proposed" ? "uwaga" : "szary"}>{p.status_nazwa}</Etykieta>
                  {p.status === "proposed" && <span className="text-muted-foreground">odpowiedź {wzgledny(p.odpowiedz_do)}{p.przypomnienia ? ` · przypomnienia: ${p.przypomnienia}` : ""}</span>}
                  <form className="flex items-center gap-1" onSubmit={(ev) => { ev.preventDefault(); post(`/przydzialy/${p.id}/stawka/`, { stawka: String(new FormData(ev.currentTarget).get("stawka") ?? "") }); }}>
                    <label className="text-xs text-muted-foreground" htmlFor={`stawka-${p.id}`}>stawka zł</label>
                    <input id={`stawka-${p.id}`} name="stawka" defaultValue={p.stawka} inputMode="decimal" placeholder="domyślna" className="h-8 w-20 rounded-md border border-input bg-card px-2 text-sm" />
                    <Button size="sm" variant="ghost" type="submit">Zapisz</Button>
                  </form>
                  <span className="ml-auto flex gap-2">
                    {p.status === "proposed" && <>
                      <Button size="sm" onClick={() => post(`/przydzialy/${p.id}/przyjmij/`)}>Potwierdź za nich</Button>
                      <Button size="sm" variant="outline" onClick={() => post(`/przydzialy/${p.id}/przypomnij/`)}>Przypomnij</Button>
                    </>}
                    {["proposed", "accepted"].includes(p.status) && <Button size="sm" variant="ghost" className="text-destructive" onClick={() => post(`/przydzialy/${p.id}/zdejmij/`)}>Zdejmij</Button>}
                  </span>
                  {p.obecnosc && p.obecnosc.length > 0 && (
                    <ul className="flex w-full flex-wrap gap-x-4 gap-y-1 text-xs" aria-label={`Na miejscu: ${p.kto}`}>
                      {p.obecnosc.map((o) => (
                        <li key={o.kto} className={o.meldunek ? "text-primary" : "text-muted-foreground"}>
                          {o.kto}: {o.meldunek ? `na miejscu ${godz(o.meldunek)}` : "jeszcze nie ma"}
                        </li>
                      ))}
                    </ul>
                  )}
                </li>
              ))}
            </ul>
            {!w.odwolane && !w.zakonczone && (
              <div className="grid gap-3 sm:grid-cols-2">
                {do_wyboru.zespoly.length === 0 ? (
                  <p className="text-sm text-muted-foreground">Nie ma jeszcze zespołów. <Link href="/zespoly/nowy/" className="text-primary hover:underline">Dodaj zespół</Link></p>
                ) : <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); if (zespol) post(`/wydarzenia/${w.id}/zaproponuj/`, { team_id: zespol }); setZespol(""); }}>
                  <select aria-label="Zespół" value={zespol} onChange={(e) => setZespol(e.target.value)} className={SELECT}>
                    <option value="">Zespół…</option>{do_wyboru.zespoly.map((o) => <option key={o.id} value={o.id}>{o.nazwa}</option>)}
                  </select>
                  <Button type="submit" variant="outline" disabled={!zespol}>Zaproponuj</Button>
                </form>}
                {do_wyboru.osoby.length === 0 ? (
                  <p className="text-sm text-muted-foreground">Nie ma jeszcze kont {branza.wykonawca.dopelniacz_mn}. <Link href="/osoby/nowy/" className="text-primary hover:underline">Dodaj osobę</Link></p>
                ) : <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); if (osoba) post(`/wydarzenia/${w.id}/zaproponuj/`, { animator_id: osoba }); setOsoba(""); }}>
                  <select aria-label={branza.wykonawca.jeden} value={osoba} onChange={(e) => setOsoba(e.target.value)} className={SELECT}>
                    <option value="">{branza.wykonawca.jeden.charAt(0).toUpperCase() + branza.wykonawca.jeden.slice(1)}…</option>
                    {do_wyboru.osoby.map((o) => <option key={o.id} value={o.id}>{o.nazwa}</option>)}
                  </select>
                  <Button type="submit" variant="outline" disabled={!osoba}>Zaproponuj</Button>
                </form>}
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="min-w-0">
          <CardHeader><CardTitle>Sprzęt</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            <ul className="space-y-1 text-sm">
              {sprzet.length === 0 && <li className="text-muted-foreground">Bez sprzętu.</li>}
              {sprzet.map((s) => (
                <li key={s.id} className="flex items-center gap-2">{s.nazwa} × {s.ilosc}
                  <button type="button" className="ml-auto text-destructive hover:underline" onClick={() => post(`/wydarzenia/${w.id}/sprzet/`, { usun: s.id })}>Zdejmij</button>
                </li>
              ))}
            </ul>
            {do_wyboru.sprzet.length > 0 ? (
              <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); if (rzecz) post(`/wydarzenia/${w.id}/sprzet/`, { equipment_id: rzecz, qty: ile }); setRzecz(""); setIle("1"); }}>
                <select aria-label="Sprzęt" value={rzecz} onChange={(e) => setRzecz(e.target.value)} className={SELECT}>
                  <option value="">Dodaj sprzęt…</option>{do_wyboru.sprzet.map((o) => <option key={o.id} value={o.id}>{o.nazwa}</option>)}
                </select>
                <input aria-label="Ilość" type="number" inputMode="numeric" min={1} value={ile} onChange={(e) => setIle(e.target.value)} className="h-9 w-16 rounded-md border border-input bg-card px-2 text-sm" />
                <Button type="submit" variant="outline" disabled={!rzecz}>Dodaj</Button>
              </form>
            ) : null}
            {do_wyboru.sprzet.length > 0 ? (
              <p className="text-xs text-muted-foreground">Ten sam sprzęt dodany ponownie zmienia ilość.</p>
            ) : <p className="text-sm text-muted-foreground">Najpierw <Link href="/sprzet/nowy/" className="text-primary hover:underline">dodaj sprzęt</Link>.</p>}
          </CardContent>
        </Card>

        <Card className="min-w-0 lg:col-span-2">
          <CardHeader><CardTitle>Wiadomości</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            <ul className="space-y-2">
              {wiadomosci.length === 0 && <li className="text-sm text-muted-foreground">Brak wiadomości.</li>}
              {wiadomosci.map((m, i) => (
                <li key={i} className="rounded-md bg-secondary p-3 text-sm">
                  <div className="mb-1 flex text-xs text-muted-foreground"><span><b>{m.kto}</b> · {wzgledny(m.kiedy)} · {m.dla_wszystkich ? "widzi obsada i organizator" : "tylko zespół"}</span>
                    <button type="button" className="ml-auto text-destructive hover:underline" onClick={() => post(`/wydarzenia/${w.id}/wiadomosc/`, { usun: m.id })}>Usuń</button></div>
                  {m.tresc}
                </li>
              ))}
            </ul>
            <form className="space-y-2" onSubmit={(e) => { e.preventDefault(); if (tresc.trim()) post(`/wydarzenia/${w.id}/wiadomosc/`, { tresc, dla_wszystkich: dlaWszystkich }); setTresc(""); }}>
              <textarea aria-label="Treść wiadomości" rows={2} value={tresc} onChange={(e) => setTresc(e.target.value)} maxLength={2000}
                className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm" placeholder="Napisz do obsady…" />
              <div className="flex items-center gap-3">
                <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={dlaWszystkich} onChange={(e) => setDlaWszystkich(e.target.checked)} className="accent-[var(--primary)]" />widzi też organizator</label>
                <Button type="submit" size="sm" className="ml-auto" disabled={!tresc.trim()}>Wyślij</Button>
              </div>
            </form>
          </CardContent>
        </Card>

        {raport && (
          <Card className="min-w-0 lg:col-span-3">
            <CardHeader><CardTitle>Raport po wydarzeniu</CardTitle></CardHeader>
            <CardContent className="text-sm">
              {raport.zlozony ? (
                <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2">
                  <dt className="text-muted-foreground">Złożony</dt><dd>{wzgledny(raport.zlozony)}</dd>
                  <dt className="text-muted-foreground first-letter:uppercase">{branza.uczestnicy}</dt><dd>{raport.uczestnicy ?? "—"}</dd>
                  <dt className="text-muted-foreground">Co poszło dobrze</dt><dd>{raport.dobrze || "—"}</dd>
                  <dt className="text-muted-foreground">Problemy</dt><dd>{raport.problemy || "—"}</dd>
                  <dt className="text-muted-foreground">Nastrój klienta</dt><dd>{raport.nastroj ? `${raport.nastroj}/5` : "—"}</dd>
                </dl>
              ) : <p className="text-muted-foreground">Czeka na raport od obsady.</p>}
            </CardContent>
          </Card>
        )}
      </div>
    </Layout>
  );
}
