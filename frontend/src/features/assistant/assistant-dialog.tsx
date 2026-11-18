import { ArrowLeft, HelpCircle, MessageSquare, PanelLeftOpen, Search, Send } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { Dossier, Message } from "@/api/schemas";
import { Badge } from "@/components/ui/badge";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { SplitPane } from "@/components/ui/split-pane";
import { PieceViewer, type PieceAOuvrir } from "@/features/documents/piece-preview";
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

type Textes = ReturnType<typeof wording>;

/** Textes de la conversation : dans un dossier, ou sur tout le portefeuille (dossier `null`). */
function wording(dossier: Dossier | null) {
  if (dossier) {
    return {
      badge: `${dossier.nom} · ${dossier.documents_count} sources`,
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

/**
 * L'assistant en plein écran, comme un espace de travail : l'historique à gauche (toujours
 * ouvert), la conversation au centre, la pièce citée à droite quand on ouvre une source. Les
 * deux séparations se redimensionnent ; un bouton en haut à gauche quitte l'assistant.
 */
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
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        hideClose
        className="left-0 top-0 h-screen max-h-none w-screen max-w-none translate-x-0 translate-y-0 overflow-hidden rounded-none border-0 p-0 shadow-none"
      >
        {/* Démonté à la fermeture : la conversation en cours se retrouve dans l'historique. */}
        {open && <AssistantWorkspace dossier={dossier} onQuit={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  );
}

const CLE_HISTORIQUE = "apc.assistant.historique.ouvert";

/** L'historique est ouvert par défaut ; le choix de le fermer est retenu dans le navigateur. */
function historiqueOuvertParDefaut(): boolean {
  try {
    return localStorage.getItem(CLE_HISTORIQUE) !== "non";
  } catch {
    return true;
  }
}

function AssistantWorkspace({ dossier, onQuit }: { dossier: Dossier | null; onQuit: () => void }) {
  const { chatId, messages, waiting, error, ask, open, reset } = useAssistantChat(dossier?.id ?? null);
  const texts = wording(dossier);
  // Pièce ouverte à droite de la conversation ; refermée quand on change de conversation.
  const [piece, setPiece] = useState<PieceAOuvrir | null>(null);
  const [historiqueOuvert, setHistoriqueOuvertBrut] = useState(historiqueOuvertParDefaut);
  const setHistoriqueOuvert = (ouvert: boolean) => {
    setHistoriqueOuvertBrut(ouvert);
    try {
      localStorage.setItem(CLE_HISTORIQUE, ouvert ? "oui" : "non");
    } catch {
      // Stockage indisponible : le choix vaut pour cette ouverture seulement.
    }
  };
  // L'historique se recharge quand une conversation est créée ou qu'une réponse arrive.
  const versionHistorique = messages.filter((m) => m.status !== "pending").length + (chatId ? 1 : 0);

  return (
    <div className="flex h-full flex-col bg-background">
      <header className="flex items-center gap-3 border-b border-border px-4 py-2.5">
        <button
          type="button"
          onClick={onQuit}
          className="flex items-center gap-1.5 rounded-md px-2 py-1.5 text-sm text-muted-foreground hover:bg-muted hover:text-foreground"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden /> Quitter l'assistant
        </button>
        {!historiqueOuvert && (
          <button
            type="button"
            onClick={() => setHistoriqueOuvert(true)}
            className="flex items-center gap-1.5 rounded-md px-2 py-1.5 text-sm text-muted-foreground hover:bg-muted hover:text-foreground"
          >
            <PanelLeftOpen className="h-4 w-4" aria-hidden /> Historique
          </button>
        )}
        <span className="h-5 w-px bg-border" aria-hidden />
        <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-secondary">
          <MessageSquare className="h-4 w-4 text-primary" aria-hidden />
        </span>
        <DialogTitle className="text-base">Assistant</DialogTitle>
        <Badge variant="outline">{texts.badge}</Badge>
        <DialogDescription className="sr-only">{texts.description}</DialogDescription>
      </header>
      <div className="min-h-0 flex-1">
        <SplitPane
          label="Redimensionner l'historique et la conversation"
          cle="apc.assistant.historique"
          defaultRatio={0.2}
          min={0.12}
          max={0.35}
          leftHidden={!historiqueOuvert}
          onCollapse={() => setHistoriqueOuvert(false)}
          left={
            <HistoryPanel
              dossierId={dossier?.id ?? null}
              currentId={chatId}
              version={versionHistorique}
              onOpen={(id) => {
                setPiece(null);
                void open(id);
              }}
              onNew={() => {
                setPiece(null);
                reset();
              }}
              onClose={() => setHistoriqueOuvert(false)}
            />
          }
          right={
            <SplitPane
              label="Redimensionner la conversation et l'aperçu de la pièce"
              cle="apc.assistant.partage"
              defaultRatio={0.5}
              left={
                <Conversation
                  texts={texts}
                  messages={messages}
                  waiting={waiting}
                  error={error}
                  onAsk={(question) => void ask(question)}
                  onOpenSource={setPiece}
                />
              }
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
          }
        />
      </div>
    </div>
  );
}

function Conversation({
  texts,
  messages,
  waiting,
  error,
  onAsk,
  onOpenSource,
}: {
  texts: Textes;
  messages: Message[];
  waiting: boolean;
  error: string | undefined;
  onAsk: (question: string) => void;
  onOpenSource: (piece: PieceAOuvrir) => void;
}) {
  const [question, setQuestion] = useState("");
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView?.({ block: "end" });
  }, [messages]);

  const envoyer = (texte: string) => {
    if (!texte.trim()) return;
    onAsk(texte);
    setQuestion("");
  };

  return (
    <div className="flex h-full flex-col">
      <div className="flex-1 overflow-y-auto px-6 py-6">
        {/* Largeur de lecture bornée, centrée, quelle que soit la largeur du panneau. */}
        <div className="mx-auto max-w-3xl space-y-4">
          {messages.length === 0 ? (
            <div className="mx-auto flex max-w-xl flex-col items-center gap-3 pt-10 text-center">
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
      </div>

      <footer className="border-t border-border px-6 py-3">
        <form
          className="mx-auto flex max-w-3xl items-end gap-2"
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
        <p className="mx-auto mt-2 max-w-3xl text-xs text-muted-foreground">ⓘ L’assistant est une IA et peut se tromper.</p>
      </footer>
    </div>
  );
}
