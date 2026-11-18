import { ChevronDown, Eye } from "lucide-react";
import { useState } from "react";
import type { Source } from "@/api/schemas";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { FileIcon } from "@/features/documents/file-icon";
import { PiecePreview, type PieceAOuvrir } from "@/features/documents/piece-preview";
import { cn } from "@/lib/utils";

export function SourcesList({ sources }: { sources: Source[] }) {
  const [open, setOpen] = useState(true);
  const [ouverte, setOuverte] = useState<PieceAOuvrir | null>(null);
  if (sources.length === 0) return null;
  return (
    <Collapsible open={open} onOpenChange={setOpen} className="border-t border-border pt-3">
      <CollapsibleTrigger className="flex items-center gap-1 text-sm font-medium text-muted-foreground">
        <ChevronDown className={cn("h-4 w-4 transition-transform", !open && "-rotate-90")} aria-hidden />
        Sources ({sources.length})
      </CollapsibleTrigger>
      <CollapsibleContent>
        <ul className="mt-2 space-y-1.5">
          {sources.map((s, i) => (
            <li key={s.document_id}>
              {/* Un clic ouvre la pièce à la page citée : l'AJ vérifie la réponse sur pièce. */}
              <button
                type="button"
                aria-label={`Ouvrir ${s.nom_fichier}, page ${s.pages[0] ?? 1}`}
                onClick={() => setOuverte({ documentId: s.document_id, nomFichier: s.nom_fichier, pages: s.pages })}
                className="group flex w-full items-center gap-3 rounded-lg border border-border px-3 py-2 text-left text-sm hover:border-primary"
              >
                {/* Numéro du renvoi [n] de la réponse, dans le même ordre. */}
                <span className="w-5 shrink-0 text-center text-xs font-semibold text-muted-foreground">{i + 1}</span>
                <FileIcon />
                <span className="min-w-0 flex-1 truncate">{s.nom_fichier}</span>
                <span className="shrink-0 text-xs text-muted-foreground">p. {s.pages.join(", ")}</span>
                <Eye className="h-4 w-4 shrink-0 text-muted-foreground group-hover:text-primary" aria-hidden />
              </button>
            </li>
          ))}
        </ul>
      </CollapsibleContent>
      <PiecePreview piece={ouverte} onClose={() => setOuverte(null)} />
    </Collapsible>
  );
}
