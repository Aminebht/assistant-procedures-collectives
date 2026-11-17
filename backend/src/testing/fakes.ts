import pino from 'pino';
import type { AiClient } from '../chats/aiClient';
import type { Db } from '../db';
import { signSession } from '../auth/tokens';

export const JWT_SECRET = 'test-secret-at-least-16-chars';
export const ETUDE_A = '00000000-0000-4000-8000-00000000000a';
export const ETUDE_B = '00000000-0000-4000-8000-00000000000b';
export const USER_A = '00000000-0000-4000-8000-0000000000a1';

export const silentLogger = pino({ level: 'silent' });

export interface RecordedQuery {
  sql: string;
  params: unknown[];
}

/**
 * Base simulée : chaque requête est enregistrée, et `respond` choisit les lignes renvoyées
 * selon le texte SQL. Les tests vérifient ainsi le cloisonnement (paramètres passés).
 */
export function fakeDb(respond: (sql: string, params: unknown[]) => unknown[] = () => []) {
  const queries: RecordedQuery[] = [];
  const db: Db = {
    async query<T>(sql: string, params: unknown[] = []) {
      queries.push({ sql, params });
      return respond(sql, params) as T[];
    },
  };
  return { db, queries };
}

export const fakeAi = (impl: AiClient['answer']): AiClient => ({ answer: impl });

export const bearer = (etudeId = ETUDE_A, userId = USER_A) =>
  `Bearer ${signSession({ sub: userId, etude_id: etudeId }, JWT_SECRET)}`;
