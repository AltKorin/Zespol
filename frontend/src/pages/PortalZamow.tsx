import { Link, useForm } from "@inertiajs/react";
import PortalLayout, { POLE_PORTALU } from "@/components/PortalLayout";
import { Button } from "@/components/ui/button";

type Props = { obiekt: string; kto: string; rodzaje: string[]; uczestnicy: string; klucz: string; dzis: string;
  bledy: Record<string, string[]>; wartosci: Record<string, unknown> };

export default function PortalZamow({ obiekt, kto, rodzaje, uczestnicy, klucz, dzis, bledy, wartosci }: Props) {
  const form = useForm({
    termin: String(wartosci.termin ?? ""), uczestnicy: String(wartosci.uczestnicy ?? ""),
    atrakcje: (Array.isArray(wartosci.atrakcje) ? wartosci.atrakcje : []) as string[],
    wiadomosc: String(wartosci.wiadomosc ?? ""), klucz: String(wartosci.klucz ?? klucz),  // klucz: podwójny klik = jedno zapytanie
  });
  const blad = (pole: string) => bledy[pole]?.join(" ");
  const pomoc = (pole: string) => (blad(pole) ? `${pole}-blad` : undefined);
  const przelacz = (r: string) => form.setData("atrakcje", form.data.atrakcje.includes(r) ? form.data.atrakcje.filter((x) => x !== r) : [...form.data.atrakcje, r]);
  return (
    <PortalLayout obiekt={obiekt} kto={kto}>
      <Link href="/portal/" className="text-sm text-muted-foreground hover:underline">← wszystkie wydarzenia</Link>
      <h1 className="mt-1 mb-1 text-2xl font-bold text-primary">Zamów termin</h1>
      <p className="mb-5 text-sm text-muted-foreground">Koordynator potwierdzi termin i obsadę — zobaczycie to tutaj i w mailu.</p>
      <form className="max-w-lg space-y-5" onSubmit={(e) => { e.preventDefault(); form.post("/portal/zamow/"); }}>
        <div className="space-y-1.5">
          <label htmlFor="termin" className="block text-sm font-medium">Termin <span aria-hidden>*</span></label>
          <input id="termin" name="termin" type="date" required min={dzis} value={form.data.termin}
            onChange={(e) => form.setData("termin", e.target.value)} className={POLE_PORTALU}
            aria-invalid={blad("termin") ? true : undefined} aria-describedby={pomoc("termin")} />
          {blad("termin") && <p id="termin-blad" className="text-sm text-destructive">{blad("termin")}</p>}
        </div>
        <div className="space-y-1.5">
          <label htmlFor="uczestnicy" className="block text-sm font-medium first-letter:uppercase">{uczestnicy} (orientacyjnie)</label>
          <input id="uczestnicy" name="uczestnicy" inputMode="numeric" pattern="[0-9]*" maxLength={4} value={form.data.uczestnicy}
            onChange={(e) => form.setData("uczestnicy", e.target.value)} className={POLE_PORTALU}
            aria-invalid={blad("uczestnicy") ? true : undefined} aria-describedby={pomoc("uczestnicy")} />
          {blad("uczestnicy") && <p id="uczestnicy-blad" className="text-sm text-destructive">{blad("uczestnicy")}</p>}
        </div>
        <fieldset className="space-y-1">
          <legend className="mb-1 text-sm font-medium">Co Was interesuje?</legend>
          {rodzaje.map((r) => (
            <label key={r} className="flex min-h-10 items-center gap-3 text-base">
              <input type="checkbox" name="atrakcje" value={r} checked={form.data.atrakcje.includes(r)} onChange={() => przelacz(r)}
                className="size-5 accent-[var(--primary)]" />
              {r}
            </label>
          ))}
        </fieldset>
        <div className="space-y-1.5">
          <label htmlFor="wiadomosc" className="block text-sm font-medium">Szczegóły (godzina, sala, turnus…)</label>
          <textarea id="wiadomosc" name="wiadomosc" rows={4} maxLength={4000} value={form.data.wiadomosc}
            onChange={(e) => form.setData("wiadomosc", e.target.value)} className={POLE_PORTALU} />
        </div>
        {Object.keys(bledy).filter((k) => !["termin", "uczestnicy"].includes(k)).length > 0 && (
          <p role="alert" className="text-sm text-destructive">{Object.entries(bledy).filter(([k]) => !["termin", "uczestnicy"].includes(k)).map(([, v]) => v.join(" ")).join(" ")}</p>
        )}
        <Button type="submit" className="min-h-12" disabled={form.processing}>Wyślij zapytanie</Button>
      </form>
    </PortalLayout>
  );
}
