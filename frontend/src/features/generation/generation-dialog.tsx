import { ArrowRight } from "lucide-react";
import { useState } from "react";
import { api } from "@/api/endpoints";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Spinner } from "@/components/ui/spinner";
import { useAsync } from "@/lib/use-async";
import { cn } from "@/lib/utils";

interface GenerationDialogProps {
  dossierId: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onGenerated: () => void;
}

export function GenerationDialog({ dossierId, open, onOpenChange, onGenerated }: GenerationDialogProps) {
  const { data: templates, loading, error: erreurGabarits } = useAsync(() => (open ? api.templates() : Promise.resolve([])), [open]);
  const [choix, setChoix] = useState<string>();
  const [enCours, setEnCours] = useState(false);
  const [erreur, setErreur] = useState<string>();

  const generer = async () => {
    if (!choix) return;
    setEnCours(true);
    setErreur(undefined);
    try {
      await api.generate(dossierId, choix);
      onGenerated();
      onOpenChange(false);
      setChoix(undefined);
    } catch (err) {
      setErreur(err instanceof Error ? err.message : "La génération a échoué.");
    } finally {
      setEnCours(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Génération documentaire</DialogTitle>
          <DialogDescription>Choisissez un gabarit. Le document apparaîtra dans « Générés ».</DialogDescription>
        </DialogHeader>
        {loading ? (
          <Spinner label="Chargement des gabarits…" />
        ) : erreurGabarits ? (
          <p role="alert" className="text-sm text-destructive">
            Les gabarits n'ont pas pu être chargés : {erreurGabarits.message}
          </p>
        ) : (
          <div role="radiogroup" aria-label="Gabarit" className="space-y-2">
            {(templates ?? []).map((t) => (
              <button
                key={t.id}
                type="button"
                role="radio"
                aria-checked={choix === t.id}
                onClick={() => setChoix(t.id)}
                className={cn(
                  "w-full rounded-lg border border-border p-3 text-left hover:border-primary",
                  choix === t.id && "border-primary bg-secondary",
                )}
              >
                <span className="block font-medium">{t.titre}</span>
                <span className="block text-sm text-muted-foreground">{t.description}</span>
              </button>
            ))}
          </div>
        )}
        {erreur && <p className="mt-3 text-sm text-destructive">{erreur}</p>}
        <div className="mt-6 flex justify-end gap-2">
          <Button variant="secondary" onClick={() => onOpenChange(false)}>
            Annuler
          </Button>
          <Button onClick={() => void generer()} disabled={!choix || enCours}>
            Générer le document <ArrowRight className="h-4 w-4" />
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
