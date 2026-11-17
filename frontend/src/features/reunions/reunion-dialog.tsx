import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { api } from "@/api/endpoints";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAsync } from "@/lib/use-async";

const reunionFormSchema = z
  .object({
    sujet: z.string().trim().min(1, "Le sujet est obligatoire."),
    date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, "Choisissez une date."),
    debut: z.string().regex(/^\d{2}:\d{2}$/, "Heure de début requise."),
    fin: z.string().regex(/^\d{2}:\d{2}$/, "Heure de fin requise."),
    lien: z.union([z.literal(""), z.string().url("Lien invalide.")]),
    dossier_id: z.string(),
  })
  .refine((v) => v.fin > v.debut, { message: "La fin doit suivre le début.", path: ["fin"] });
type ReunionForm = z.infer<typeof reunionFormSchema>;

interface ReunionDialogProps {
  open: boolean;
  defaultDate: string;
  onOpenChange: (open: boolean) => void;
  onCreated: () => void;
}

export function ReunionDialog({ open, defaultDate, onOpenChange, onCreated }: ReunionDialogProps) {
  const { data: dossiers } = useAsync(() => (open ? api.dossiers(false) : Promise.resolve([])), [open]);
  const [erreur, setErreur] = useState<string>();
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ReunionForm>({
    resolver: zodResolver(reunionFormSchema),
    values: { sujet: "", date: defaultDate, debut: "09:00", fin: "10:00", lien: "", dossier_id: "" },
  });

  const submit = handleSubmit(async ({ lien, dossier_id, ...rest }) => {
    setErreur(undefined);
    try {
      await api.createReunion({
        ...rest,
        ...(lien ? { lien } : {}),
        ...(dossier_id ? { dossier_id } : {}),
      });
      reset();
      onCreated();
      onOpenChange(false);
    } catch (err) {
      setErreur(err instanceof Error ? err.message : "La réunion n'a pas pu être créée.");
    }
  });

  const champErreur = (message?: string) =>
    message ? <p className="text-sm text-destructive">{message}</p> : null;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Nouvelle réunion</DialogTitle>
          <DialogDescription>Planifiez une réunion, rattachée ou non à un dossier.</DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} noValidate className="space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="sujet">Sujet</Label>
            <Input id="sujet" placeholder="Ex. Réunion dossier …" {...register("sujet")} />
            {champErreur(errors.sujet?.message)}
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="date">Date</Label>
              <Input id="date" type="date" {...register("date")} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="debut">Début</Label>
              <Input id="debut" type="time" {...register("debut")} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="fin">Fin</Label>
              <Input id="fin" type="time" {...register("fin")} />
            </div>
          </div>
          <p className="text-xs text-muted-foreground">Heure de Paris.</p>
          {champErreur(errors.date?.message ?? errors.debut?.message ?? errors.fin?.message)}
          <div className="space-y-1.5">
            <Label htmlFor="lien">Lien de la réunion (optionnel)</Label>
            <Input id="lien" placeholder="https://…" {...register("lien")} />
            {champErreur(errors.lien?.message)}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="dossier_id">Dossier (optionnel)</Label>
            <select
              id="dossier_id"
              className="h-10 w-full rounded-lg border border-input bg-card px-3 text-sm"
              {...register("dossier_id")}
            >
              <option value="">Aucun dossier</option>
              {(dossiers ?? []).map((d) => (
                <option key={d.id} value={d.id}>
                  {d.nom}
                </option>
              ))}
            </select>
          </div>
          {erreur && <p className="text-sm text-destructive">{erreur}</p>}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => onOpenChange(false)}>
              Annuler
            </Button>
            <Button type="submit" disabled={isSubmitting}>
              Créer la réunion
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
