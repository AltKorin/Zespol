import { router } from "@inertiajs/react";
import { useState, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";

type Ocena = { nazwa: string; mozna: boolean; tekst: string; zamiast: { akcja: string; etykieta: string } | null };

/** Usuwanie zawsze z potwierdzeniem i skutkiem z serwera (apps/panel/usuwanie.py): co zniknie albo co blokuje
 *  i jaka jest akcja zastępcza (ukryj / wyłącz / odwołaj). */
export function Usun({ url, przycisk }: { url: string; przycisk: ReactNode }) {
  const [ocena, setOcena] = useState<Ocena | null>(null);
  const [otwarte, setOtwarte] = useState(false);
  const otworz = (o: boolean) => {
    setOtwarte(o);
    if (o) fetch(url, { headers: { Accept: "application/json" } }).then((r) => r.json()).then(setOcena);
    else setOcena(null);
  };
  const wyslij = (zamiast?: string) => { setOtwarte(false); router.post(url, zamiast ? { zamiast } : {}); };
  return (
    <Dialog open={otwarte} onOpenChange={otworz}>
      <DialogTrigger asChild>{przycisk}</DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{ocena ? (ocena.mozna ? `Usunąć: ${ocena.nazwa}?` : `Nie da się usunąć: ${ocena.nazwa}`) : "Sprawdzam…"}</DialogTitle>
          <DialogDescription>{ocena?.tekst ?? " "}</DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button variant="outline" onClick={() => otworz(false)}>Anuluj</Button>
          {ocena?.zamiast && <Button onClick={() => wyslij(ocena.zamiast!.akcja)}>{ocena.zamiast.etykieta}</Button>}
          {ocena?.mozna && <Button variant="destructive" onClick={() => wyslij()}>Usuń</Button>}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
