import { ShieldCheck } from "lucide-react";
import { Progress } from "@/components/ui/progress";

function niveau(score: number): { label: string; color: string } {
  if (score >= 0.7) return { label: "Élevée", color: "bg-green-500" };
  if (score >= 0.4) return { label: "Moyenne", color: "bg-orange-400" };
  return { label: "Faible", color: "bg-red-500" };
}

/** Indice de confiance : une barre, sans chiffre visible (la valeur n'est que dans l'ARIA). */
export function ConfidenceBar({ score }: { score: number }) {
  const clamped = Math.min(1, Math.max(0, score));
  const { label, color } = niveau(clamped);
  const valeur = clamped.toFixed(2).replace(".", ",");
  return (
    <div className="flex items-center gap-3 rounded-lg bg-muted px-3 py-2">
      <ShieldCheck className="h-4 w-4 text-muted-foreground" aria-hidden />
      <span className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
        Indice de confiance
      </span>
      <Progress
        value={clamped}
        max={1}
        className="flex-1"
        indicatorClassName={color}
        aria-label={`Indice de confiance : ${valeur} sur 1 — ${label}`}
      />
    </div>
  );
}
