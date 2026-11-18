import { History, PanelLeftClose, SquarePen } from "lucide-react";
import { api } from "@/api/endpoints";
import { Spinner } from "@/components/ui/spinner";
import { formatDateTime } from "@/lib/format";
import { useAsync } from "@/lib/use-async";
import { cn } from "@/lib/utils";

/**
 * Historique des conversations de l'utilisateur, toujours ouvert à gauche de la conversation :
 * celles du dossier ouvert, ou celles du portefeuille depuis l'accueil. Un clic rouvre la
 * conversation ; « Nouvelle conversation » repart d'une page blanche.
 * `version` : la liste se recharge quand elle change (nouvelle conversation, nouvelle réponse).
 */
export function HistoryPanel({
  dossierId,
  currentId,
  version,
  onOpen,
  onNew,
  onClose,
}: {
  dossierId: string | null;
  currentId: string | null;
  version: number;
  onOpen: (chatId: string) => void;
  onNew: () => void;
  /** Ferme complètement le panneau ; il se rouvre depuis la barre du haut. */
  onClose: () => void;
}) {
  const { data: conversations, loading, error } = useAsync(() => api.chats(dossierId), [dossierId, version]);

  return (
    <aside aria-label="Historique des conversations" className="flex h-full flex-col bg-muted/40">
      <div className="flex items-center gap-1 p-2">
        <button
          type="button"
          onClick={onNew}
          className="flex min-w-0 flex-1 items-center gap-2 rounded-md border border-border bg-card px-3 py-2 text-sm hover:border-primary"
        >
          <SquarePen className="h-4 w-4 shrink-0 text-primary" aria-hidden />
          <span className="truncate">Nouvelle conversation</span>
        </button>
        <button
          type="button"
          aria-label="Fermer l'historique"
          title="Fermer l'historique"
          onClick={onClose}
          className="shrink-0 rounded-md p-2 text-muted-foreground hover:bg-muted"
        >
          <PanelLeftClose className="h-4 w-4" />
        </button>
      </div>
      <h2 className="flex items-center gap-2 px-4 pb-1 pt-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
        <History className="h-3.5 w-3.5" aria-hidden /> Historique
      </h2>
      <div className="flex-1 overflow-y-auto p-2">
        {loading && !conversations ? (
          <Spinner label="Chargement de l'historique…" />
        ) : error ? (
          <p role="alert" className="p-2 text-xs text-destructive">
            L'historique n'a pas pu être chargé.
          </p>
        ) : !conversations || conversations.length === 0 ? (
          <p className="p-2 text-xs text-muted-foreground">Aucune conversation pour l'instant.</p>
        ) : (
          <ul className="space-y-1">
            {conversations.map((c) => (
              <li key={c.id}>
                <button
                  type="button"
                  onClick={() => onOpen(c.id)}
                  aria-current={c.id === currentId ? "true" : undefined}
                  className={cn(
                    "w-full rounded-md px-3 py-2 text-left hover:bg-card",
                    c.id === currentId && "bg-card ring-1 ring-primary",
                  )}
                >
                  <span className="line-clamp-2 text-sm">{c.titre}</span>
                  <span className="mt-0.5 block text-xs text-muted-foreground">
                    {formatDateTime(c.derniere_activite)}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </aside>
  );
}
