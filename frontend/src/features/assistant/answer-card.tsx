import { Copy } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { Message } from "@/api/schemas";
import type { PieceAOuvrir } from "@/features/documents/piece-preview";
import { Spinner } from "@/components/ui/spinner";
import { ConfidenceBar } from "./confidence-bar";
import { numeroDeSource, renvoisCliquables } from "./renvois";
import { SourcesList } from "./sources-list";
import { VerificationPanel } from "./verification-panel";

export function AnswerCard({ message, onOpenSource }: { message: Message; onOpenSource: (piece: PieceAOuvrir) => void }) {
  return (
    <div className="space-y-3 rounded-lg border border-border bg-card p-4">
      <div className="flex items-center justify-between">
        <span className="text-sm font-semibold text-primary">Assistant</span>
        {message.status === "done" && (
          <button
            type="button"
            aria-label="Copier la réponse"
            onClick={() => void navigator.clipboard.writeText(message.content)}
            className="rounded-md p-1 text-muted-foreground hover:bg-muted"
          >
            <Copy className="h-4 w-4" />
          </button>
        )}
      </div>

      {message.status === "pending" ? (
        <div className="space-y-2">
          <div className="h-3 w-3/4 animate-pulse rounded bg-muted" />
          <div className="h-3 w-1/2 animate-pulse rounded bg-muted" />
          <Spinner label="Rédaction de la réponse…" />
        </div>
      ) : message.status === "error" ? (
        <p className="text-sm text-destructive">{message.content || "La réponse n'a pas pu être rédigée."}</p>
      ) : (
        <>
          <div className="prose-answer text-sm leading-relaxed [&_li]:ml-5 [&_ol]:list-decimal [&_p]:my-2 [&_table]:my-2 [&_table]:border-collapse [&_td]:border [&_td]:border-border [&_td]:px-2 [&_td]:py-1 [&_th]:border [&_th]:border-border [&_th]:bg-muted [&_th]:px-2 [&_th]:py-1 [&_ul]:list-disc">
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                // Un renvoi [n] ouvre la pièce citée, comme dans la liste des sources.
                a: ({ href, children }) => {
                  const n = numeroDeSource(href);
                  const source = n === null ? undefined : message.sources[n - 1];
                  if (!source) {
                    return (
                      <a href={href} target="_blank" rel="noreferrer" className="text-primary underline">
                        {children}
                      </a>
                    );
                  }
                  return (
                    <button
                      type="button"
                      aria-label={`Ouvrir la source ${n}, ${source.nom_fichier}`}
                      onClick={() =>
                        onOpenSource({ documentId: source.document_id, nomFichier: source.nom_fichier, pages: source.pages })
                      }
                      className="text-xs font-semibold text-primary hover:underline"
                    >
                      {children}
                    </button>
                  );
                },
              }}
            >
              {renvoisCliquables(message.content, message.sources.length)}
            </ReactMarkdown>
          </div>
          {/* Vérifiée par un second LLM : les affirmations ; sinon, l'indice des chiffres. */}
          {message.verification ? (
            <VerificationPanel
              verification={message.verification}
              sources={message.sources}
              onOpenSource={onOpenSource}
            />
          ) : (
            message.confidence !== null && <ConfidenceBar score={message.confidence} />
          )}
          <SourcesList sources={message.sources} onOpen={onOpenSource} />
        </>
      )}
    </div>
  );
}
