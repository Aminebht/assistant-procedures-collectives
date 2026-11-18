import { ShieldCheck } from "lucide-react";
import { Progress } from "@/components/ui/progress";

/**
 * Indice de vérification (champ `confidence` de l'API) : la part des montants et dates de la
 * réponse retrouvés tels quels dans les pièces citées. Couleur neutre, sans « élevée » ni
 * « faible » : un chiffre absent des pièces est souvent un calcul (un total, un écart), que l'AJ
 * doit vérifier, pas une erreur.
 */
export function ConfidenceBar({ score }: { score: number }) {
  const clamped = Math.min(1, Math.max(0, score));
  const pourcentage = `${Math.round(clamped * 100)} %`;
  return (
    <div className="flex items-center gap-3 rounded-lg bg-muted px-3 py-2">
      <ShieldCheck className="h-4 w-4 shrink-0 text-muted-foreground" aria-hidden />
      <span
        className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground"
        title="Les chiffres absents des pièces sont souvent des calculs (totaux, écarts) à vérifier."
      >
        Chiffres retrouvés dans les pièces citées
      </span>
      <Progress
        value={clamped}
        max={1}
        className="flex-1"
        indicatorClassName="bg-slate-500"
        aria-label={`Chiffres retrouvés dans les pièces citées : ${pourcentage}`}
      />
      <span className="shrink-0 text-xs font-semibold text-muted-foreground">{pourcentage}</span>
    </div>
  );
}
