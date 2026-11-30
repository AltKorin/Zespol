import { router, useForm, usePage } from "@inertiajs/react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { SUDOMIE_HUB } from "@/lib/sudomie";
import type { Wspolne } from "@/lib/typy";

const POLE = "w-full rounded-md border border-input bg-card px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring";

export default function Logowanie({ blad, sso, demo_konta }: { blad: string; sso: { nazwa: string } | null; demo_konta: string[] }) {
  const { marka, komunikaty, demo } = usePage<Wspolne>().props;
  const form = useForm({ login: "", haslo: "" });
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-secondary px-4">
      <Card className="w-full max-w-sm">
        <CardContent className="space-y-5 pt-2">
          <div className="text-center">
            <h1 className="text-2xl font-bold text-primary">{marka}</h1>
            <p className="text-sm text-muted-foreground">Zaloguj się do panelu albo do swoich zleceń w telefonie.</p>
          </div>
          {demo && demo_konta.length > 0 && (
            <div className="space-y-2 rounded-md bg-akcent/15 p-3 text-sm">
              <p><b>Wypróbuj bez rejestracji.</b> Dane są przykładowe i wracają do stanu początkowego co godzinę.</p>
              <div className="grid gap-2">
                {demo_konta.map((k) => (
                  <Button key={k} type="button" onClick={() => router.post(`/demo/${k}/`)}>{k === "animator" ? "Wejdź jako animator — telefon" : k === "hotel" ? "Wejdź jako hotel — portal klienta" : "Wejdź jako koordynator — panel"}</Button>
                ))}
              </div>
            </div>
          )}
          {komunikaty.map((k, i) => <p key={i} role="status" className="rounded-md bg-secondary p-3 text-sm">{k.tekst}</p>)}
          {sso && (
            <>
              <Button asChild className="w-full"><a href={`/oidc/login/?next=${encodeURIComponent(new URLSearchParams(window.location.search).get("next") ?? "/")}`}>Zaloguj przez {sso.nazwa}</a></Button>
              <div className="flex items-center gap-3 text-xs text-muted-foreground"><span className="h-px flex-1 bg-border" />albo loginem i hasłem<span className="h-px flex-1 bg-border" /></div>
            </>
          )}
          <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); form.post(window.location.pathname + window.location.search, { preserveState: true }); }}>
            <div className="space-y-1.5">
              <label htmlFor="login" className="block text-sm font-medium">Login</label>
              <input id="login" name="username" required autoFocus autoComplete="username" autoCapitalize="none" autoCorrect="off" spellCheck={false}
                value={form.data.login} onChange={(e) => form.setData("login", e.target.value)} className={POLE} />
            </div>
            <div className="space-y-1.5">
              <label htmlFor="haslo" className="block text-sm font-medium">Hasło</label>
              <input id="haslo" name="password" type="password" required autoComplete="current-password" aria-invalid={blad ? true : undefined}
                aria-describedby={blad ? "blad-logowania" : undefined} value={form.data.haslo} onChange={(e) => form.setData("haslo", e.target.value)} className={POLE} />
              {blad && <p id="blad-logowania" role="alert" className="text-sm text-destructive">{blad}</p>}
            </div>
            <Button className="w-full" variant={sso ? "outline" : "default"} disabled={form.processing}>{form.processing ? "Loguję…" : "Zaloguj"}</Button>
          </form>
        </CardContent>
      </Card>
      <p className="text-xs text-muted-foreground">Wykonanie: <a className="underline" href="https://sudomie.pl/" rel="noopener">sudomie</a> · <a className="underline" href="https://github.com/AltKorin/Zespol" rel="noopener">open source</a> · <a className="underline" href={SUDOMIE_HUB.url}>{SUDOMIE_HUB.pl}</a></p>
    </div>
  );
}
