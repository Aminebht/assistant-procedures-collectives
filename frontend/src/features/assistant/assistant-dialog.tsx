import { HelpCircle, History, MessageSquare, Search, Send, SquarePen, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { Dossier } from "@/api/schemas";
import { Badge } from "@/components/ui/badge";
import { Dialog, DialogClose, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { SplitPane } from "@/components/ui/split-pane";
import { PieceViewer, type PieceAOuvrir } from "@/features/documents/piece-preview";
import { cn } from "@/lib/utils";
import { AnswerCard } from "./answer-card";
import { HistoryPanel } from "./history-panel";
import { useAssistantChat } from "./use-assistant-chat";

function suggestedQuestions(debiteur: string): string[] {
  return [
    `Quel est le montant du passif déclaré de ${debiteur} ?`,
    `Résume les offres de reprise de ${debiteur}.`,
    `Quels sont les baux de ${debiteur} ?`,
    `Quels sont les contrats de prêt de ${debiteur} ?`,
  ];
}

/** Questions sans dossier nommé : l'assistant retrouve lui-même le ou les dossiers. */
const PORTFOLIO_QUESTIONS = [
  "Quelles créances l'URSSAF a-t-elle déclarées ?",
  "Quel repreneur a été retenu, et pour quel prix ?",
  "Quels baux sont sous-loués, et à qui ?",
  "Quelles banques ont accordé des prêts, et pour quels montants ?",
];

/** Textes de la conversation : dans un dossier, ou sur tout le portefeuille (dossier `null`). */
function wording(dossier: Dossier | null) {
  if (dossier) {
    return {
      badge: `${dossier.documents_count} sources`,
      description: `Questions sur les documents du dossier ${dossier.nom}`,
      title: "Interrogez ce dossier",
      intro: "Posez une question sur les documents du dossier. Les réponses citent les pièces utilisées.",
      suggestions: suggestedQuestions(dossier.debiteur),
      placeholder: "Posez une question sur ce dossier...",
    };
  }
  return {
    badge: "Tout le portefeuille",
    description: "Questions sur l'ensemble des dossiers de votre étude",
    title: "Interrogez votre portefeuille",
    intro:
      "Posez une question sur vos dossiers, même sans les nommer : l'assistant retrouve le ou les dossiers concernés. Les réponses citent les pièces utilisées.",
    suggestions: PORTFOLIO_QUESTIONS,
    placeholder: "Posez une question sur vos dossiers...",
  };
}

function AssistantConversation({
  dossier,
  onOpenSource,
}: {
  dossier: Dossier | null;
  onOpenSource: (piece: PieceAOuvrir) => void;
}) {
  const { chatId, messages, waiting, error, ask, open, reset } = useAssistantChat(dossier?.id ?? null);
  const texts = wording(dossier);
  const [question, setQuestion] = useState("");
  const [historique, setHistorique] = useState(false);
  // L'historique se recharge quand une conversation est créée ou qu'une réponse arrive.
  const versionHistorique = messages.filter((m) => m.status !== "pending").length + (chatId ? 1 : 0);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView?.({ block: "end" });
  }, [messages]);

  const envoyer = (texte: string) => {
    void ask(texte);
    setQuestion("");
  };

  return (
    <div className="flex h-full">
      {historique && (
        <HistoryPanel
          dossierId={dossier?.id ?? null}
          currentId={chatId}
          version={versionHistorique}
          onOpen={(id) => void open(id)}
          onClose={() => setHistorique(false)}
        />
      )}
      <div className="flex h-full min-w-0 flex-1 flex-col">
      <header className="flex items-center gap-3 border-b border-border px-5 py-3">
        <button
          type="button"
          aria-label={historique ? "Masquer l'historique" : "Afficher l'historique"}
          aria-pressed={historique}
          onClick={() => setHistorique((h) => !h)}
          className={cn("rounded-md p-1.5 text-muted-foreground hover:bg-muted", historique && "bg-muted text-primary")}
        >
          <History className="h-4 w-4" />
        </button>
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-secondary">
          <MessageSquare className="h-4 w-4 text-primary" aria-hidden />
        </span>
        <DialogTitle className="text-base">Assistant</DialogTitle>
        <Badge variant="outline">{texts.badge}</Badge>
        <DialogDescription className="sr-only">{texts.description}</DialogDescription>
        <div className="ml-auto flex items-center gap-1">
          {chatId && (
            <button
              type="button"
              aria-label="Nouvelle conversation"
              onClick={reset}
              className="rounded-md p-1.5 text-muted-foreground hover:bg-muted"
            >
              <SquarePen className="h-4 w-4" />
            </button>
          )}
          <DialogClose aria-label="Fermer" className="rounded-md p-1.5 text-muted-foreground hover:bg-muted">
            <X className="h-4 w-4" />
          </DialogClose>
        </div>
      </header>

      <div className="flex-1 space-y-4 overflow-y-auto px-5 py-4">
        {messages.length === 0 ? (
          <div className="mx-auto flex max-w-xl flex-col items-center gap-3 pt-6 text-center">
            <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-secondary">
              <HelpCircle className="h-5 w-5 text-primary" aria-hidden />
            </span>
            <h3 className="text-lg font-semibold">{texts.title}</h3>
            <p className="text-sm text-muted-foreground">{texts.intro}</p>
            <div className="mt-2 w-full space-y-2">
              {texts.suggestions.map((q) => (
                <button
                  key={q}
                  type="button"
                  disabled={waiting}
                  onClick={() => envoyer(q)}
                  className="flex w-full items-center justify-center gap-2 rounded-lg border border-border px-3 py-2 text-sm hover:border-primary"
                >
                  <Search className="h-4 w-4 text-primary" aria-hidden />
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((m) =>
            m.role === "user" ? (
              <div key={m.id} className="ml-auto max-w-[75%] rounded-lg bg-secondary px-4 py-2 text-sm">
                {m.content}
              </div>
            ) : (
              <AnswerCard key={m.id} message={m} onOpenSource={onOpenSource} />
            ),
          )
        )}
        {error && <p className="text-sm text-destructive">{error}</p>}
        <div ref={bottom} />
      </div>

      <footer className="border-t border-border px-5 py-3">
        <form
          className="flex items-end gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            envoyer(question);
          }}
        >
          <Textarea
            rows={2}
            value={question}
            placeholder={texts.placeholder}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                envoyer(question);
              }
            }}
            className="rounded-xl"
          />
          <button
            type="submit"
            aria-label="Envoyer la question"
            disabled={waiting || !question.trim()}
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground disabled:opacity-50"
          >
            {waiting ? <Spinner className="[&_svg]:text-primary-foreground" /> : <Send className="h-4 w-4" />}
          </button>
        </form>
        <p className="mt-2 text-xs text-muted-foreground">ⓘ L’assistant est une IA et peut se tromper.</p>
      </footer>
      </div>
    </div>
  );
}

export function AssistantDialog({
  dossier,
  open,
  onOpenChange,
}: {
  /** `null` : l'assistant interroge tout le portefeuille de l'étude (page d'accueil). */
  dossier: Dossier | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  // Pièce ouverte à droite de la conversation : la fenêtre s'élargit, une barre les sépare.
  const [piece, setPiece] = useState<PieceAOuvrir | null>(null);
  const fermer = (ouvert: boolean) => {
    if (!ouvert) setPiece(null);
    onOpenChange(ouvert);
  };
  return (
    <Dialog open={open} onOpenChange={fermer}>
      <DialogContent
        hideClose
        className={cn(
          "max-h-[calc(100vh-2rem)] overflow-hidden p-0",
          piece ? "h-[calc(100vh-2rem)] max-w-[calc(100vw-2rem)]" : "h-[675px] max-w-[900px]",
        )}
      >
        {/* Démonté à la fermeture : pas d'historique, chaque ouverture repart de zéro. */}
        {open && (
          <SplitPane
            label="Redimensionner la conversation et l'aperçu de la pièce"
            cle="apc.assistant.partage"
            defaultRatio={0.45}
            left={<AssistantConversation dossier={dossier} onOpenSource={setPiece} />}
            right={
              piece && (
                <PieceViewer
                  // Une autre source (ou une autre page) recharge le panneau.
                  key={`${piece.documentId}:${piece.pages.join(",")}`}
                  piece={piece}
                  onClose={() => setPiece(null)}
                />
              )
            }
          />
        )}
      </DialogContent>
    </Dialog>
  );
}
