import type { Ton } from "@/lib/typy";
import { cn } from "@/lib/utils";

const KLASY: Record<Ton, string> = {
  alarm: "bg-destructive/10 text-destructive", uwaga: "bg-ostrzezenie/15 text-ostrzezenie",
  ok: "bg-primary/10 text-primary", info: "bg-akcent/15 text-[#8a3a1f]", szary: "bg-secondary text-muted-foreground",
};

export function Etykieta({ ton, children }: { ton: Ton; children: React.ReactNode }) {
  return <span className={cn("inline-block h-fit shrink-0 rounded-full px-2 py-0.5 text-xs font-medium", KLASY[ton])}>{children}</span>;
}

export function Obsada({ obsada }: { obsada: { nazwa: string; kolor: string | null }[] }) {
  return (
    <>
      {obsada.map((o, i) => (
        <span key={i} className="inline-flex items-center gap-1 rounded bg-secondary px-2 py-0.5 text-xs">
          {o.kolor && <span aria-hidden className="size-2 rounded-full" style={{ background: o.kolor }} />}
          {o.nazwa}
        </span>
      ))}
    </>
  );
}
