import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "@/api/endpoints";
import type { Message } from "@/api/schemas";

export const POLL_INTERVAL_MS = 1500;

const isPending = (messages: Message[]) => {
  const last = [...messages].reverse().find((m) => m.role === "assistant");
  return last?.status === "pending";
};

/**
 * Conversation avec l'assistant, comme sur la plateforme : PUT /chats à la première question,
 * POST du message, puis interrogation de GET …/messages jusqu'à la réponse (pas de streaming).
 * Le back borne l'attente (`AI_TIMEOUT_MS`) : une réponse finit toujours `done` ou `error`.
 * `dossierId` à `null` : conversation sur tout le portefeuille (page d'accueil).
 */
export function useAssistantChat(dossierId: string | null) {
  const [chatId, setChatId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [waiting, setWaiting] = useState(false);
  const [error, setError] = useState<string>();
  const timer = useRef<ReturnType<typeof setTimeout>>();
  // Chaque conversation a son numéro : une réponse réseau d'une conversation abandonnée
  // (« Nouvelle conversation », fermeture) ne touche plus l'état. Le démontage l'incrémente aussi.
  const generation = useRef(0);
  // Verrou synchrone : deux envois dans le même rendu ne créent pas deux conversations.
  const sending = useRef(false);

  useEffect(() => {
    return () => {
      generation.current += 1;
      clearTimeout(timer.current);
    };
  }, []);

  const poll = useCallback((id: string, gen: number) => {
    timer.current = setTimeout(async () => {
      try {
        const latest = await api.messages(id);
        if (gen !== generation.current) return;
        setMessages(latest);
        if (isPending(latest)) poll(id, gen);
        else {
          sending.current = false;
          setWaiting(false);
        }
      } catch {
        if (gen !== generation.current) return;
        sending.current = false;
        setError("La réponse n'a pas pu être récupérée.");
        setWaiting(false);
      }
    }, POLL_INTERVAL_MS);
  }, []);

  const ask = useCallback(
    async (question: string) => {
      const content = question.trim();
      if (!content || sending.current) return;
      sending.current = true;
      const gen = generation.current;
      setWaiting(true);
      setError(undefined);
      try {
        const id = chatId ?? (await api.createChat(dossierId)).id;
        if (gen !== generation.current) return;
        setChatId(id);
        const { user_message, assistant_message } = await api.postMessage(id, content);
        if (gen !== generation.current) return;
        setMessages((prev) => [...prev, user_message, assistant_message]);
        poll(id, gen);
      } catch {
        if (gen !== generation.current) return;
        sending.current = false;
        setError("La question n'a pas pu être envoyée.");
        setWaiting(false);
      }
    },
    [chatId, dossierId, poll],
  );

  /** Rouvre une conversation de l'historique ; reprend l'attente si sa réponse est en cours. */
  const open = useCallback(
    async (id: string) => {
      generation.current += 1;
      const gen = generation.current;
      clearTimeout(timer.current);
      sending.current = false;
      setError(undefined);
      setChatId(id);
      setMessages([]);
      setWaiting(true);
      try {
        const loaded = await api.messages(id);
        if (gen !== generation.current) return;
        setMessages(loaded);
        if (isPending(loaded)) {
          sending.current = true;
          poll(id, gen);
        } else setWaiting(false);
      } catch {
        if (gen !== generation.current) return;
        setError("La conversation n'a pas pu être chargée.");
        setWaiting(false);
      }
    },
    [poll],
  );

  const reset = useCallback(() => {
    generation.current += 1;
    sending.current = false;
    clearTimeout(timer.current);
    setChatId(null);
    setMessages([]);
    setWaiting(false);
    setError(undefined);
  }, []);

  return { chatId, messages, waiting, error, ask, open, reset };
}
