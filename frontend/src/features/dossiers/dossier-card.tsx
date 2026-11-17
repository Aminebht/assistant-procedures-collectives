import { Folder } from "lucide-react";
import { Link } from "react-router-dom";
import type { Dossier } from "@/api/schemas";
import { formatDate } from "@/lib/format";

export function DossierCard({ dossier }: { dossier: Dossier }) {
  return (
    <Link
      to={`/projects/${dossier.id}`}
      className="group flex h-40 flex-col justify-between rounded-lg border border-border bg-card p-5 shadow-sm transition-colors hover:border-primary"
    >
      <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-secondary">
        <Folder className="h-5 w-5 text-primary" aria-hidden />
      </span>
      <span>
        <span className="block font-semibold group-hover:text-primary">{dossier.nom}</span>
        <span className="block text-sm text-muted-foreground">Créé le {formatDate(dossier.created_at)}</span>
      </span>
    </Link>
  );
}
