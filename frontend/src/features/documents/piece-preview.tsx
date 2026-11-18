import { Download, FileText, X } from "lucide-react";
import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { downloadFile, fileObjectUrl, fileText } from "@/api/client";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Spinner } from "@/components/ui/spinner";
import { cn } from "@/lib/utils";

export interface PieceAOuvrir {
  documentId: string;
  nomFichier: string;
  /** Pages citées par la réponse : la première s'ouvre, les autres sont à un clic. */
  pages: number[];
  /** Document généré (Markdown) plutôt que pièce (PDF) : affiché mis en forme. */
  genere?: boolean;
}

/** Mise en forme du Markdown, comme les réponses de l'assistant. */
export const MARKDOWN =
  "text-sm leading-relaxed [&_h1]:mb-3 [&_h1]:text-xl [&_h1]:font-semibold [&_h2]:mb-2 [&_h2]:mt-4 [&_h2]:font-semibold [&_li]:ml-5 [&_ol]:list-decimal [&_p]:my-2 [&_table]:my-2 [&_table]:border-collapse [&_td]:border [&_td]:border-border [&_td]:px-2 [&_td]:py-1 [&_th]:border [&_th]:border-border [&_th]:bg-muted [&_th]:px-2 [&_th]:py-1 [&_ul]:list-disc";

/**
 * Réglages de la visionneuse PDF du navigateur, passés dans l'ancre : la page citée, sans la
 * colonne des miniatures (navpanes=0), page ajustée à la largeur du panneau (view=FitH).
 */
function parametresVisionneuse(page: number): string {
  return `page=${page}&navpanes=0&view=FitH`;
}

function cheminDe(piece: PieceAOuvrir): string {
  return piece.genere ? `/generated-documents/${piece.documentId}/file` : `/documents/${piece.documentId}/file`;
}

/** L'aperçu dans une grande fenêtre, pour la page d'un dossier (hors de la conversation). */
export function PieceDialog({ piece, onClose }: { piece: PieceAOuvrir | null; onClose: () => void }) {
  return (
    <Dialog open={piece !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent hideClose className="h-[calc(100vh-2rem)] max-w-5xl overflow-hidden p-0">
        <DialogTitle className="sr-only">Aperçu de {piece?.nomFichier}</DialogTitle>
        <DialogDescription className="sr-only">Aperçu du document, sans le télécharger</DialogDescription>
        {piece && <PieceViewer piece={piece} onClose={onClose} />}
      </DialogContent>
    </Dialog>
  );
}

/**
 * Panneau d'aperçu d'une pièce, ouverte à la page citée, à côté de la conversation : l'AJ
 * vérifie la réponse sur pièce sans la quitter. Le PDF passe par l'API (cloisonnée à l'étude)
 * et s'affiche dans la visionneuse du navigateur.
 */
export function PieceViewer({ piece, onClose }: { piece: PieceAOuvrir; onClose: () => void }) {
  return piece.genere ? <GeneratedViewer piece={piece} onClose={onClose} /> : <PdfViewer piece={piece} onClose={onClose} />;
}

function PdfViewer({ piece, onClose }: { piece: PieceAOuvrir; onClose: () => void }) {
  const chemin = cheminDe(piece);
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
      <EnTete piece={piece} chemin={chemin} page={page} onPage={setPage} onClose={onClose} />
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
            src={`${url}#${parametresVisionneuse(page)}`}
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

function GeneratedViewer({ piece, onClose }: { piece: PieceAOuvrir; onClose: () => void }) {
  const chemin = cheminDe(piece);
  const [texte, setTexte] = useState<string>();
  const [erreur, setErreur] = useState<string>();

  useEffect(() => {
    let annule = false;
    fileText(chemin)
      .then((t) => !annule && setTexte(t))
      .catch((err: unknown) => {
        if (!annule) setErreur(err instanceof Error ? err.message : "Document introuvable.");
      });
    return () => {
      annule = true;
    };
  }, [chemin]);

  return (
    <section aria-label={`Aperçu : ${piece.nomFichier}`} className="flex h-full flex-col bg-card">
      <EnTete piece={piece} chemin={chemin} onClose={onClose} />
      <div className="flex-1 overflow-y-auto px-8 py-6">
        {erreur ? (
          <p role="alert" className="text-sm text-destructive">
            Le document n'a pas pu être ouvert : {erreur}
          </p>
        ) : texte === undefined ? (
          <Spinner label="Ouverture du document…" />
        ) : (
          <article className={cn("mx-auto max-w-3xl", MARKDOWN)}>
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{texte}</ReactMarkdown>
          </article>
        )}
      </div>
    </section>
  );
}

function EnTete({
  piece,
  chemin,
  page,
  onPage,
  onClose,
}: {
  piece: PieceAOuvrir;
  chemin: string;
  page?: number;
  onPage?: (page: number) => void;
  onClose: () => void;
}) {
  return (
    <header className="flex items-center gap-3 border-b border-border px-4 py-3">
      <FileText className="h-4 w-4 shrink-0 text-primary" aria-hidden />
      <h2 className="min-w-0 flex-1 truncate text-sm font-semibold" title={piece.nomFichier}>
        {piece.nomFichier}
      </h2>
      {onPage && piece.pages.length > 1 && (
        <div className="flex items-center gap-1" aria-label="Pages citées">
          {piece.pages.map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => onPage(p)}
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
  );
}
