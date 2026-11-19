import { z } from "zod";

export const userSchema = z.object({
  id: z.string(),
  email: z.string(),
  prenom: z.string(),
  nom: z.string(),
  etude: z.object({ id: z.string(), nom: z.string(), slug: z.string() }),
});
export type User = z.infer<typeof userSchema>;

export const loginResponseSchema = z.object({ token: z.string(), user: userSchema });

export const procedureSchema = z.enum([
  "sauvegarde",
  "sauvegarde_acceleree",
  "redressement_judiciaire",
  "liquidation_judiciaire",
  "plan_de_cession",
]);
export type Procedure = z.infer<typeof procedureSchema>;

export const dossierSchema = z.object({
  id: z.string(),
  nom: z.string(),
  debiteur: z.string(),
  procedure: procedureSchema,
  tribunal: z.string(),
  numero_repertoire: z.string(),
  date_ouverture: z.string(),
  date_publication_bodacc: z.string().nullable(),
  documents_count: z.number(),
  created_at: z.string(),
  archived: z.boolean(),
});
export type Dossier = z.infer<typeof dossierSchema>;

export const folderSchema = z.object({
  id: z.string(),
  parent_id: z.string().nullable(),
  nom: z.string(),
});
export type Folder = z.infer<typeof folderSchema>;

export const documentSchema = z.object({
  id: z.string(),
  folder_id: z.string().nullable(),
  nom_fichier: z.string(),
  type_piece: z.string(),
  pages: z.number(),
  taille_octets: z.number(),
  created_at: z.string(),
});
export type DocumentPiece = z.infer<typeof documentSchema>;

export const templateSchema = z.object({
  id: z.string(),
  titre: z.string(),
  description: z.string(),
});
export type Template = z.infer<typeof templateSchema>;

export const generatedDocumentSchema = z.object({
  id: z.string(),
  gabarit: z.string(),
  nom_fichier: z.string(),
  created_at: z.string(),
});
export type GeneratedDocument = z.infer<typeof generatedDocumentSchema>;

export const reunionSchema = z.object({
  id: z.string(),
  sujet: z.string(),
  debut: z.string(),
  fin: z.string(),
  lien: z.string().nullable(),
  dossier: z.object({ id: z.string(), nom: z.string() }).nullable(),
});
export type Reunion = z.infer<typeof reunionSchema>;

export const chatSchema = z.object({
  id: z.string(),
  dossier_id: z.string().nullable(),
  created_at: z.string(),
});
export type Chat = z.infer<typeof chatSchema>;

/** Une conversation de l'historique : son titre est sa première question. */
export const chatResumeSchema = z.object({
  id: z.string(),
  dossier_id: z.string().nullable(),
  created_at: z.string(),
  titre: z.string(),
  derniere_activite: z.string(),
});
export type ChatResume = z.infer<typeof chatResumeSchema>;

export const sourceSchema = z.object({
  document_id: z.string(),
  nom_fichier: z.string(),
  pages: z.array(z.number()),
});
export type Source = z.infer<typeof sourceSchema>;

/** Jugement d'une affirmation de la réponse par le second LLM, contre les extraits cités. */
export const affirmationSchema = z.object({
  texte: z.string(),
  /** Numéros des sources [n] qui la concernent. */
  renvois: z.array(z.number()),
  verdict: z.enum(["confirmee", "contredite", "non_trouvee"]),
  explication: z.string(),
});
export type Affirmation = z.infer<typeof affirmationSchema>;

export const verificationSchema = z.object({
  affirmations: z.array(affirmationSchema),
  appuyees: z.number(),
  total: z.number(),
  modele: z.string(),
});
export type Verification = z.infer<typeof verificationSchema>;

export const messageSchema = z.object({
  id: z.string(),
  role: z.enum(["user", "assistant"]),
  content: z.string(),
  status: z.enum(["pending", "done", "error"]),
  confidence: z.number().nullable(),
  sources: z.array(sourceSchema),
  /** null : pas de second LLM vérificateur (désactivé, en panne, ou rien à vérifier). */
  verification: verificationSchema.nullish(),
  created_at: z.string(),
});
export type Message = z.infer<typeof messageSchema>;

export const postMessageResponseSchema = z.object({
  user_message: messageSchema,
  assistant_message: messageSchema,
});
