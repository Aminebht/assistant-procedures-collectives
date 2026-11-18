import { Download, FileText, X } from "lucide-react";
import { useEffect, useState } from "react";
import { downloadFile, fileObjectUrl } from "@/api/client";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { cn } from "@/lib/utils";

export interface PieceAOuvrir {
  documentId: string;
  nomFichier: string;
  /** Pages citées par la réponse : la première s'ouvre, les autres sont à un clic. */
  pages: number[];
}

/**
 * Panneau d'aperçu d'une pièce, ouverte à la page citée, à côté de la conversation : l'AJ
 * vérifie la réponse sur pièce sans la quitter. Le PDF passe par l'API (cloisonnée à l'étude)
 * et s'affiche dans la visionneuse du navigateur.
 */
export function PieceViewer({ piece, onClose }: { piece: PieceAOuvrir; onClose: () => void }) {
  const chemin = `/documents/${piece.documentId}/file`;
  const [url, setUrl] = useState<string>();
  const [erreur, setErreur] = useState<string>();
  const [page, setPage] = useState(piece.pages[0] ?? 1);

  useEffect(() => {
    let annule = false;
    let cree: string | undefined;
    fileObjectUrl(chemin)
      .then((u) => {
        cree = u;
        if (annule) URL.revokeObjectURL(u);
        else setUrl(u);
      })
      .catch((err: unknown) => {
        if (!annule) setErreur(err instanceof Error ? err.message : "Pièce introuvable.");
      });
    return () => {
      annule = true;
      if (cree) URL.revokeObjectURL(cree);
    };
  }, [chemin]);

  return (
    <section aria-label={`Aperçu : ${piece.nomFichier}`} className="flex h-full flex-col bg-card">
      <header className="flex items-center gap-3 border-b border-border px-4 py-3">
        <FileText className="h-4 w-4 shrink-0 text-primary" aria-hidden />
        <h2 className="min-w-0 flex-1 truncate text-sm font-semibold" title={piece.nomFichier}>
          {piece.nomFichier}
        </h2>
        {piece.pages.length > 1 && (
          <div className="flex items-center gap-1" aria-label="Pages citées">
            {piece.pages.map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setPage(p)}
                aria-pressed={p === page}
                className={cn(
                  "rounded-md border border-border px-2 py-0.5 text-xs",
                  p === page ? "border-primary text-primary" : "text-muted-foreground hover:border-primary",
                )}
              >
                p. {p}
              </button>
            ))}
          </div>
        )}
        <Button variant="outline" size="sm" onClick={() => void downloadFile(chemin, piece.nomFichier)}>
          <Download className="h-4 w-4" /> Télécharger
        </Button>
        <button
          type="button"
          aria-label="Fermer l'aperçu"
          onClick={onClose}
          className="rounded-md p-1.5 text-muted-foreground hover:bg-muted"
        >
          <X className="h-4 w-4" />
        </button>
      </header>
      <div className="flex-1 bg-muted">
        {erreur ? (
          <p role="alert" className="p-6 text-sm text-destructive">
            La pièce n'a pas pu être ouverte : {erreur}
          </p>
        ) : url ? (
          // La clé recharge la visionneuse : changer seulement l'ancre #page ne la déplace pas.
          <iframe
            key={page}
            title={`${piece.nomFichier}, page ${page}`}
            src={`${url}#page=${page}`}
            className="h-full w-full"
          />
        ) : (
          <div className="p-6">
            <Spinner label="Ouverture de la pièce…" />
          </div>
        )}
      </div>
    </section>
  );
}
