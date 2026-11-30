import { Link, router, usePage } from "@inertiajs/react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import type { Wspolne } from "@/lib/typy";

/** Link z maila: GET pokazuje przycisk, POST loguje — skaner poczty (otwiera GET) nikogo nie zaloguje. */
export default function PortalWejdz({ osoba, token }: { osoba: { obiekt: string; kto: string } | null; token: string }) {
  const { marka } = usePage<Wspolne>().props;
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-secondary px-4">
      <Card className="w-full max-w-sm">
        <CardContent className="space-y-4 pt-2 text-center">
          <p className="text-sm text-muted-foreground">{marka}</p>
          {osoba ? <>
            <h1 className="text-xl font-bold text-primary">Dzień dobry, {osoba.kto}</h1>
            <p className="text-sm">Wydarzenia w <b>{osoba.obiekt}</b>.</p>
            <Button className="min-h-12 w-full" onClick={() => router.post(`/portal/wejdz/${token}/`)}>Zobacz wydarzenia</Button>
          </> : <>
            <h1 className="text-xl font-bold text-primary">Ten link już nie działa</h1>
            <p className="text-sm text-muted-foreground">Linki są ważne 7 dni, a po zmianie osób w hotelu stare przestają działać.</p>
            <Button asChild className="min-h-12 w-full"><Link href="/portal/logowanie/">Wyślij mi nowy link</Link></Button>
          </>}
        </CardContent>
      </Card>
    </div>
  );
}
