import { ChevronDown } from "lucide-react";
import { useState } from "react";
import type { Source } from "@/api/schemas";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { FileIcon } from "@/features/documents/file-icon";
import { cn } from "@/lib/utils";

export function SourcesList({ sources }: { sources: Source[] }) {
  const [open, setOpen] = useState(true);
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
              {/* Comme sur la plateforme : un clic sur une source n'ouvre rien. */}
              <button
                type="button"
                className="flex w-full items-center gap-3 rounded-lg border border-border px-3 py-2 text-left text-sm hover:border-primary"
              >
                {/* Numéro du renvoi [n] de la réponse, dans le même ordre. */}
                <span className="w-5 shrink-0 text-center text-xs font-semibold text-muted-foreground">{i + 1}</span>
                <FileIcon />
                <span className="min-w-0 flex-1 truncate">{s.nom_fichier}</span>
                <span className="shrink-0 text-xs text-muted-foreground">p. {s.pages.join(", ")}</span>
              </button>
            </li>
          ))}
        </ul>
      </CollapsibleContent>
    </Collapsible>
  );
}
