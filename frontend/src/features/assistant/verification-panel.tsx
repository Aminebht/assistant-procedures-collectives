import { ChevronDown, ShieldCheck } from "lucide-react";
import { useState } from "react";
import type { Affirmation, Source, Verification } from "@/api/schemas";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { Progress } from "@/components/ui/progress";
import type { PieceAOuvrir } from "@/features/documents/piece-preview";
import { cn } from "@/lib/utils";

const VERDICTS: Record<Affirmation["verdict"], { libelle: string; classe: string }> = {
  confirmee: { libelle: "Confirmée", classe: "bg-emerald-50 text-emerald-800" },
  contredite: { libelle: "Contredite", classe: "bg-destructive/10 text-destructive" },
  non_trouvee: { libelle: "Non trouvée", classe: "bg-amber-50 text-amber-800" },
};

/**
 * Vérification de la réponse par un second LLM (`VERIFICATEUR`) : chaque affirmation jugée contre
 * les pièces citées. Les affirmations à vérifier par l'AJ sont listées d'abord ; un renvoi [n]
 * ouvre la pièce citée.
 */
export function VerificationPanel({
  verification,
  sources,
  onOpenSource,
}: {
  verification: Verification;
  sources: Source[];
  onOpenSource: (piece: PieceAOuvrir) => void;
}) {
  const [voirConfirmees, setVoirConfirmees] = useState(false);
  const { appuyees, total } = verification;
  const aVerifier = verification.affirmations.filter((a) => a.verdict !== "confirmee");
  const confirmees = verification.affirmations.filter((a) => a.verdict === "confirmee");
  const resume = `${appuyees} sur ${total}`;

  return (
    <div className="space-y-2 rounded-lg bg-muted px-3 py-2">
      <div className="flex items-center gap-3">
        <ShieldCheck className="h-4 w-4 shrink-0 text-muted-foreground" aria-hidden />
        <span className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
          Affirmations appuyées par les pièces citées
        </span>
        <Progress
          value={total ? appuyees / total : 0}
          max={1}
          className="flex-1"
          indicatorClassName="bg-slate-500"
          aria-label={`Affirmations appuyées par les pièces citées : ${resume}`}
        />
        <span className="shrink-0 text-xs font-semibold text-muted-foreground">{resume}</span>
      </div>

      {aVerifier.length > 0 && (
        <ul className="space-y-1.5" aria-label="Affirmations à vérifier">
          {aVerifier.map((a, i) => (
            <LigneAffirmation key={i} affirmation={a} sources={sources} onOpenSource={onOpenSource} />
          ))}
        </ul>
      )}

      {confirmees.length > 0 && (
        <Collapsible open={voirConfirmees} onOpenChange={setVoirConfirmees}>
          <CollapsibleTrigger className="flex items-center gap-1 text-xs font-medium text-muted-foreground">
            <ChevronDown className={cn("h-3.5 w-3.5 transition-transform", !voirConfirmees && "-rotate-90")} aria-hidden />
            Affirmations confirmées ({confirmees.length})
          </CollapsibleTrigger>
          <CollapsibleContent>
            <ul className="mt-1.5 space-y-1.5">
              {confirmees.map((a, i) => (
                <LigneAffirmation key={i} affirmation={a} sources={sources} onOpenSource={onOpenSource} />
              ))}
            </ul>
          </CollapsibleContent>
        </Collapsible>
      )}
    </div>
  );
}

function LigneAffirmation({
  affirmation,
  sources,
  onOpenSource,
}: {
  affirmation: Affirmation;
  sources: Source[];
  onOpenSource: (piece: PieceAOuvrir) => void;
}) {
  const verdict = VERDICTS[affirmation.verdict];
  return (
    <li className="flex items-start gap-2 rounded-md bg-card px-2.5 py-1.5 text-sm">
      <span className={cn("mt-0.5 shrink-0 rounded px-1.5 py-0.5 text-[11px] font-semibold", verdict.classe)}>
        {verdict.libelle}
      </span>
      <div className="min-w-0 flex-1">
        <p>
          {affirmation.texte}
          {affirmation.renvois.map((n) => {
            const source = sources[n - 1];
            if (!source) return null;
            return (
              <button
                key={n}
                type="button"
                aria-label={`Ouvrir la source ${n}, ${source.nom_fichier}`}
                onClick={() =>
                  onOpenSource({ documentId: source.document_id, nomFichier: source.nom_fichier, pages: source.pages })
                }
                className="ml-1 text-xs font-semibold text-primary hover:underline"
              >
                [{n}]
              </button>
            );
          })}
        </p>
        {affirmation.explication && <p className="text-xs text-muted-foreground">{affirmation.explication}</p>}
      </div>
    </li>
  );
}
