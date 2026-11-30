import { router, useForm, usePage } from "@inertiajs/react";
import { POLE_PORTALU } from "@/components/PortalLayout";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import type { Wspolne } from "@/lib/typy";

/** Logowanie bez hasła: e-mail → link w poczcie. Ta sama odpowiedź dla każdego adresu (nie zdradzamy listy). */
export default function PortalLogowanie({ wyslano, demo }: { wyslano: boolean; demo: boolean }) {
  const { marka } = usePage<Wspolne>().props;
  const form = useForm({ email: "", strona: "" });
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-secondary px-4">
      <Card className="w-full max-w-sm">
        <CardContent className="space-y-5 pt-2">
          <div className="text-center">
            <h1 className="text-2xl font-bold text-primary">{marka}</h1>
            <p className="text-sm text-muted-foreground">Portal dla hoteli i ośrodków: Wasze wydarzenia, status i wiadomości od koordynatora.</p>
          </div>
          {wyslano ? (
            <p role="status" className="rounded-md bg-primary/10 p-3 text-sm">
              Jeśli ten adres jest na naszej liście, link do portalu jest już w poczcie (sprawdźcie też folder spam).
              Link działa 7 dni. Nie dostaliście maila? Napiszcie do koordynatora, żeby dodał Wasz adres.
            </p>
          ) : (
            <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); form.post("/portal/logowanie/"); }}>
              <div className="space-y-1.5">
                <label htmlFor="email" className="block text-sm font-medium">Służbowy e-mail</label>
                <input id="email" name="email" type="email" required autoFocus autoComplete="email" autoCapitalize="none"
                  autoCorrect="off" spellCheck={false} enterKeyHint="send" inputMode="email" value={form.data.email}
                  onChange={(e) => form.setData("email", e.target.value)} className={POLE_PORTALU} aria-describedby="email-pomoc" />
                <p id="email-pomoc" className="text-xs text-muted-foreground">Wyślemy link — bez hasła i zakładania konta.</p>
              </div>
              {/* pole-pułapka dla botów: niewidoczne, poza Tab i czytnikiem ekranu */}
              <input name="strona" tabIndex={-1} aria-hidden autoComplete="off" value={form.data.strona}
                onChange={(e) => form.setData("strona", e.target.value)} className="absolute -left-[9999px] size-px opacity-0" />
              <Button type="submit" className="min-h-12 w-full" disabled={form.processing}>Wyślij mi link</Button>
            </form>
          )}
          {demo && (
            <Button type="button" variant="outline" className="min-h-12 w-full" onClick={() => router.post("/demo/hotel/")}>
              Wejdź jako hotel (demo, bez maila)
            </Button>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
