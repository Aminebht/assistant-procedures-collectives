import { History, X } from "lucide-react";
import { api } from "@/api/endpoints";
import { Spinner } from "@/components/ui/spinner";
import { formatDateTime } from "@/lib/format";
import { useAsync } from "@/lib/use-async";
import { cn } from "@/lib/utils";

/**
 * Historique des conversations de l'utilisateur, à gauche de la conversation : celles du dossier
 * ouvert, ou celles du portefeuille depuis l'accueil. Un clic rouvre la conversation.
 * `version` : la liste se recharge quand elle change (nouvelle conversation, nouvelle réponse).
 */
export function HistoryPanel({
  dossierId,
  currentId,
  version,
  onOpen,
  onClose,
}: {
  dossierId: string | null;
  currentId: string | null;
  version: number;
  onOpen: (chatId: string) => void;
  onClose: () => void;
}) {
  const { data: conversations, loading, error } = useAsync(() => api.chats(dossierId), [dossierId, version]);

  return (
    <aside aria-label="Historique des conversations" className="flex w-64 shrink-0 flex-col border-r border-border bg-muted/40">
      <header className="flex items-center gap-2 border-b border-border px-4 py-3">
        <History className="h-4 w-4 text-primary" aria-hidden />
        <h2 className="flex-1 text-sm font-semibold">Historique</h2>
        <button
          type="button"
          aria-label="Fermer l'historique"
          onClick={onClose}
          className="rounded-md p-1 text-muted-foreground hover:bg-muted"
        >
          <X className="h-4 w-4" />
        </button>
      </header>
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
