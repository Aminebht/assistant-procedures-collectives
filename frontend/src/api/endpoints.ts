import { z } from "zod";
import { apiFetch } from "./client";
import {
  chatResumeSchema,
  chatSchema,
  documentSchema,
  dossierSchema,
  folderSchema,
  generatedDocumentSchema,
  loginResponseSchema,
  messageSchema,
  postMessageResponseSchema,
  reunionSchema,
  templateSchema,
  userSchema,
} from "./schemas";

export const api = {
  login: (email: string, password: string) =>
    apiFetch("/auth/login", loginResponseSchema, { method: "POST", body: { email, password } }),
  me: () => apiFetch("/users/me", userSchema),

  dossiers: (archived: boolean) =>
    apiFetch(`/projects?archived=${archived}`, z.array(dossierSchema)),
  dossier: (id: string) => apiFetch(`/projects/${id}`, dossierSchema),
  folders: (dossierId: string) => apiFetch(`/folders/project/${dossierId}`, z.array(folderSchema)),
  documents: (dossierId: string) =>
    apiFetch(`/documents/project/${dossierId}`, z.array(documentSchema)),

  templates: () => apiFetch("/generated-documents/templates", z.array(templateSchema)),
  generatedDocuments: (dossierId: string) =>
    apiFetch(`/generated-documents/project/${dossierId}`, z.array(generatedDocumentSchema)),
  generate: (dossierId: string, gabarit: string) =>
    apiFetch("/generated-documents", generatedDocumentSchema, {
      method: "POST",
      body: { project_id: dossierId, gabarit },
    }),

  reunions: (from: string, to: string) =>
    apiFetch(`/meetings?from=${from}&to=${to}`, z.array(reunionSchema)),
  createReunion: (body: {
    sujet: string;
    date: string;
    debut: string;
    fin: string;
    lien?: string;
    dossier_id?: string;
  }) => apiFetch("/meetings", reunionSchema, { method: "POST", body }),

  /** Historique de l'utilisateur : les conversations d'un dossier, ou du portefeuille (`null`). */
  chats: (dossierId: string | null) =>
    apiFetch(dossierId ? `/chats?dossier_id=${dossierId}` : "/chats", z.array(chatResumeSchema)),
  /** `null` : conversation sur tout le portefeuille, l'assistant retrouve le ou les dossiers. */
  createChat: (dossierId: string | null) =>
    apiFetch("/chats", chatSchema, { method: "PUT", body: { dossier_id: dossierId } }),
  postMessage: (chatId: string, content: string) =>
    apiFetch(`/chats/${chatId}/messages`, postMessageResponseSchema, {
      method: "POST",
      body: { content },
    }),
  messages: (chatId: string) => apiFetch(`/chats/${chatId}/messages`, z.array(messageSchema)),
};
