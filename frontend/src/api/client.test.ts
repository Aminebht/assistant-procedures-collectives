import { z } from "zod";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiFetch, tokenStore, UNAUTHORIZED_EVENT } from "./client";

function mockFetch(status: number, body: unknown) {
  const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status }));
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

describe("apiFetch", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("envoie le jeton et le corps JSON, puis valide la réponse", async () => {
    tokenStore.set("jeton-test");
    const fetchMock = mockFetch(201, { id: "c1" });

    const result = await apiFetch("/chats", z.object({ id: z.string() }), {
      method: "PUT",
      body: { dossier_id: "d1" },
    });

    expect(result).toEqual({ id: "c1" });
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/chats");
    expect(init.method).toBe("PUT");
    expect(init.body).toBe(JSON.stringify({ dossier_id: "d1" }));
    const headers = new Headers(init.headers);
    expect(headers.get("Authorization")).toBe("Bearer jeton-test");
    expect(headers.get("Content-Type")).toBe("application/json");
  });

  it("déconnecte sur un 401", async () => {
    tokenStore.set("jeton-expire");
    mockFetch(401, { error: "Jeton invalide" });
    const listener = vi.fn();
    window.addEventListener(UNAUTHORIZED_EVENT, listener);

    await expect(apiFetch("/users/me", z.unknown())).rejects.toEqual(new ApiError(401, "Jeton invalide"));

    expect(tokenStore.get()).toBeNull();
    expect(listener).toHaveBeenCalledOnce();
    window.removeEventListener(UNAUTHORIZED_EVENT, listener);
  });

  it("rejette une réponse qui ne respecte pas le schéma", async () => {
    mockFetch(200, { id: 42 });
    await expect(apiFetch("/x", z.object({ id: z.string() }))).rejects.toThrow();
  });
});
