import type { z } from "zod";

const TOKEN_KEY = "apc.token";
export const API_PREFIX = "/api/v1";
export const UNAUTHORIZED_EVENT = "apc:unauthorized";

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function send(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = tokenStore.get();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body !== undefined) headers.set("Content-Type", "application/json");

  const response = await fetch(`${API_PREFIX}${path}`, { ...init, headers });
  if (response.status === 401 && token) {
    tokenStore.clear();
    window.dispatchEvent(new Event(UNAUTHORIZED_EVENT));
  }
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null);
    const message =
      body && typeof body === "object" && "error" in body && typeof body.error === "string"
        ? body.error
        : `Erreur ${response.status}`;
    throw new ApiError(response.status, message);
  }
  return response;
}

/** Appelle l'API et valide la réponse avec un schéma zod. */
export async function apiFetch<S extends z.ZodTypeAny>(
  path: string,
  schema: S,
  init: { method?: string; body?: unknown } = {},
): Promise<z.infer<S>> {
  const response = await send(path, {
    method: init.method ?? "GET",
    body: init.body === undefined ? undefined : JSON.stringify(init.body),
  });
  return schema.parse(await response.json());
}

/**
 * Adresse locale (blob:) d'un fichier protégé, pour l'afficher dans la page : un simple lien
 * n'enverrait pas l'en-tête d'authentification. À libérer avec `URL.revokeObjectURL`.
 */
export async function fileObjectUrl(path: string): Promise<string> {
  const blob = await (await send(path)).blob();
  return URL.createObjectURL(blob);
}

/** Texte d'un fichier protégé (un document généré, en Markdown). */
export async function fileText(path: string): Promise<string> {
  return (await send(path)).text();
}

/** Télécharge un fichier protégé (l'en-tête d'authentification interdit un simple lien). */
export async function downloadFile(path: string, fileName: string): Promise<void> {
  const blob = await (await send(path)).blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = fileName;
  link.click();
  URL.revokeObjectURL(url);
}
