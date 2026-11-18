import { z } from 'zod';

export const sourceSchema = z.object({
  document_id: z.string().uuid(),
  nom_fichier: z.string(),
  pages: z.array(z.number().int().positive()),
});

const answerSchema = z.object({
  answer: z.string(),
  confidence: z.number().min(0).max(1).nullable(),
  sources: z.array(sourceSchema),
});

export type AiAnswer = z.infer<typeof answerSchema>;

export interface AnswerRequest {
  question: string;
  etude_id: string;
  /** null : question sur tout le portefeuille de l'étude, l'IA retrouve le ou les dossiers. */
  dossier_id: string | null;
}

export interface AiClient {
  answer(request: AnswerRequest): Promise<AiAnswer>;
}

/** Le fournisseur du LLM ou des embeddings a refusé faute de quota (l'ai-backend répond 429). */
export class AiQuotaError extends Error {}

/** Client HTTP du ai-backend (`POST /v1/assistant/reply`). */
export function createAiClient(baseUrl: string, internalToken: string, timeoutMs = 240_000): AiClient {
  return {
    async answer(request) {
      const response = await fetch(new URL('/v1/assistant/reply', baseUrl), {
        method: 'POST',
        headers: { 'content-type': 'application/json', 'x-internal-token': internalToken },
        body: JSON.stringify(request),
        signal: AbortSignal.timeout(timeoutMs),
      });
      if (response.status === 429) {
        throw new AiQuotaError(`ai-backend a répondu 429 : ${await response.text()}`);
      }
      if (!response.ok) {
        throw new Error(`ai-backend a répondu ${response.status} : ${await response.text()}`);
      }
      return answerSchema.parse(await response.json());
    },
  };
}
