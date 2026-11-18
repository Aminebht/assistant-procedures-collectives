import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Message } from "@/api/schemas";
import { POLL_INTERVAL_MS, useAssistantChat } from "./use-assistant-chat";

const message = (overrides: Partial<Message>): Message => ({
  id: "m",
  role: "assistant",
  content: "",
  status: "done",
  confidence: null,
  sources: [],
  created_at: "2026-11-02T10:00:00Z",
  ...overrides,
});

const userMsg = message({ id: "u1", role: "user", content: "Question ?" });
const pending = message({ id: "a1", status: "pending" });
const done = message({ id: "a1", content: "Réponse.", confidence: 0.8 });

const json = (status: number, body: unknown) => new Response(JSON.stringify(body), { status });

describe("useAssistantChat", () => {
  let calls: string[];

  beforeEach(() => {
    vi.useFakeTimers();
    calls = [];
    let polls = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init: RequestInit) => {
        calls.push(`${init.method} ${url}`);
        if (init.method === "PUT") return json(201, { id: "c1", dossier_id: "d1", created_at: "x" });
        if (init.method === "POST") return json(201, { user_message: userMsg, assistant_message: pending });
        polls += 1;
        return json(200, polls < 2 ? [userMsg, pending] : [userMsg, done]);
      }),
    );
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("crée la conversation, envoie la question, puis interroge jusqu'à la réponse", async () => {
    const { result } = renderHook(() => useAssistantChat("d1"));

    await act(() => result.current.ask("Question ?"));
    expect(calls).toEqual(["PUT /api/v1/chats", "POST /api/v1/chats/c1/messages"]);
    expect(result.current.waiting).toBe(true);
    expect(result.current.messages.at(-1)?.status).toBe("pending");

    await act(() => vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS));
    expect(result.current.waiting).toBe(true);

    await act(() => vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS));
    expect(calls.slice(2)).toEqual(["GET /api/v1/chats/c1/messages", "GET /api/v1/chats/c1/messages"]);
    expect(result.current.waiting).toBe(false);
    expect(result.current.messages.at(-1)?.content).toBe("Réponse.");

    await act(() => vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS * 3));
    expect(calls).toHaveLength(4);
  });

  it("crée une conversation sans dossier depuis l'accueil", async () => {
    const { result } = renderHook(() => useAssistantChat(null));

    await act(() => result.current.ask("Question ?"));
    const [, put] = vi.mocked(fetch).mock.calls[0] as [string, RequestInit];
    expect(put.method).toBe("PUT");
    expect(JSON.parse(String(put.body))).toEqual({ dossier_id: null });
  });

  it("réutilise la conversation pour la question suivante", async () => {
    const { result } = renderHook(() => useAssistantChat("d1"));
    await act(() => result.current.ask("Question ?"));
    await act(() => vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS * 2));
    await act(() => result.current.ask("Autre ?"));
    expect(calls.filter((c) => c.startsWith("PUT"))).toHaveLength(1);
  });

  it("n'envoie qu'une question quand deux envois partent dans le même rendu", async () => {
    const { result } = renderHook(() => useAssistantChat("d1"));
    await act(() => Promise.all([result.current.ask("Question ?"), result.current.ask("Question ?")]));
    expect(calls).toEqual(["PUT /api/v1/chats", "POST /api/v1/chats/c1/messages"]);
  });

  it("ignore la réponse d'une conversation abandonnée par « Nouvelle conversation »", async () => {
    let release: (r: Response) => void = () => undefined;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init: RequestInit) => {
        calls.push(`${init.method} ${url}`);
        if (init.method === "PUT") return json(201, { id: "c1", dossier_id: "d1", created_at: "x" });
        if (init.method === "POST") return json(201, { user_message: userMsg, assistant_message: pending });
        return new Promise<Response>((resolve) => {
          release = resolve;
        });
      }),
    );
    const { result } = renderHook(() => useAssistantChat("d1"));
    await act(() => result.current.ask("Question ?"));
    await act(() => vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS)); // GET en vol
    act(() => result.current.reset());

    await act(async () => release(json(200, [userMsg, pending])));
    await act(() => vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS * 3));

    expect(result.current.messages).toEqual([]);
    expect(result.current.chatId).toBeNull();
    expect(calls.filter((c) => c.startsWith("GET"))).toHaveLength(1);
  });
});

describe("useAssistantChat.open", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("rouvre une conversation de l'historique avec ses messages", async () => {
    const urls: string[] = [];
    const question = message({ id: "u1", role: "user", content: "Question ?" });
    const reponse = message({ id: "a1", content: "Réponse." });
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        urls.push(url);
        return new Response(JSON.stringify([question, reponse]), { status: 200 });
      }),
    );
    const { result } = renderHook(() => useAssistantChat(null));
    await act(() => result.current.open("c9"));
    expect(urls).toEqual(["/api/v1/chats/c9/messages"]);
    expect(result.current.chatId).toBe("c9");
    expect(result.current.messages.map((m) => m.content)).toEqual(["Question ?", "Réponse."]);
    expect(result.current.waiting).toBe(false);
  });
});
