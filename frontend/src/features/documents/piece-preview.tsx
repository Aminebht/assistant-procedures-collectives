import { Download, FileText, X } from "lucide-react";
import { useEffect, useState } from "react";
import { downloadFile, fileObjectUrl } from "@/api/client";
import { Button } from "@/components/ui/button";
import { Dialog, DialogClose, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Spinner } from "@/components/ui/spinner";
import { cn } from "@/lib/utils";

export interface PieceAOuvrir {
  documentId: string;
  nomFichier: string;
  /** Pages citées par la réponse : la première s'ouvre, les autres sont à un clic. */
  pages: number[];
}

/**
 * Aperçu d'une pièce dans l'application, ouverte à la page citée : l'AJ vérifie la réponse dans
 * la pièce sans quitter la conversation. Le PDF passe par l'API (cloisonnée à l'étude) et
 * s'affiche dans la visionneuse du navigateur.
 */
export function PiecePreview({ piece, onClose }: { piece: PieceAOuvrir | null; onClose: () => void }) {
  return (
    <Dialog open={piece !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent hideClose className="flex h-[90vh] max-w-5xl flex-col gap-0 p-0">
        {piece && <Apercu piece={piece} />}
      </DialogContent>
    </Dialog>
  );
}

function Apercu({ piece }: { piece: PieceAOuvrir }) {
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
    <>
      <header className="flex items-center gap-3 border-b border-border px-5 py-3">
        <FileText className="h-4 w-4 shrink-0 text-primary" aria-hidden />
        <DialogTitle className="min-w-0 flex-1 truncate text-base">{piece.nomFichier}</DialogTitle>
        <DialogDescription className="sr-only">Aperçu de la pièce, ouverte à la page {page}</DialogDescription>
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
        <DialogClose aria-label="Fermer l'aperçu" className="rounded-md p-1.5 text-muted-foreground hover:bg-muted">
          <X className="h-4 w-4" />
        </DialogClose>
      </header>
      <div className="flex-1 bg-muted">
        {erreur ? (
          <p role="alert" className="p-6 text-sm text-destructive">
            La pièce n'a pas pu être ouverte : {erreur}
          </p>
        ) : url ? (
          // La clé recharge la visionneuse : changer seulement l'ancre #page ne la déplace pas.
          <iframe key={page} title={`${piece.nomFichier}, page ${page}`} src={`${url}#page=${page}`} className="h-full w-full" />
        ) : (
          <div className="p-6">
            <Spinner label="Ouverture de la pièce…" />
          </div>
        )}
      </div>
    </>
  );
}
