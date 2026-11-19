import { Router } from 'express';
import { z } from 'zod';
import { sessionOf } from '../auth/middleware';
import type { Db } from '../db';
import { assertDossierInEtude } from '../dossiers/access';
import { asyncHandler, notFound } from '../http/errors';
import { uuidParam } from '../http/params';
import type { Logger } from '../logger';
import { AiQuotaError, type AiClient } from './aiClient';

export const QUOTA_MESSAGE = 'Quota du fournisseur atteint, voir README (« Clés et quotas »).';
export const ERROR_MESSAGE = 'Une erreur est survenue pendant la rédaction de la réponse.';
export const INTERRUPTED_MESSAGE = "La réponse n'est jamais arrivée (service interrompu). Posez la question à nouveau.";

/** Au-delà du délai de l'IA, plus rien ne viendra compléter une réponse `pending`. */
const STALE_MARGIN_MS = 60_000;

// Sans dossier (absent ou null) : la conversation porte sur tout le portefeuille de l'étude.
const createChatBody = z.object({ dossier_id: z.string().uuid().nullish() });
const postMessageBody = z.object({ content: z.string().trim().min(1).max(4000) });
// Sans dossier_id : les conversations de portefeuille (posées depuis l'accueil).
const listChatsQuery = z.object({ dossier_id: z.string().uuid().optional() });

/** Au plus autant de conversations dans l'historique : les plus récentes d'abord. */
const HISTORY_LIMIT = 50;

const MESSAGE_COLUMNS = 'id, role, content, status, confidence, sources, verification, created_at';

interface ChatRow {
  id: string;
  dossier_id: string | null;
}

interface MessageRow {
  id: string;
  role: 'user' | 'assistant';
}

export function chatsRouter(db: Db, ai: AiClient, logger: Logger, aiTimeoutMs = 240_000): Router {
  const router = Router();

  /** Une conversation de l'étude, sinon 404. */
  async function findChat(chatId: string, etudeId: string, userId: string): Promise<ChatRow> {
    const [chat] = await db.query<ChatRow>(
      'select id, dossier_id from chats where id = $1 and etude_id = $2 and user_id = $3',
      [chatId, etudeId, userId],
    );
    if (!chat) throw notFound('Conversation');
    return chat;
  }

  /**
   * Calcule la réponse en arrière-plan ; le front la récupère par polling. Ne rejette jamais :
   * appelée sans `await`, une promesse rejetée arrêterait le processus Node.
   */
  async function answerInBackground(messageId: string, question: string, etudeId: string, dossierId: string | null) {
    try {
      const result = await ai.answer({ question, etude_id: etudeId, dossier_id: dossierId });
      await db.query(
        `update messages set content = $2, status = 'done', confidence = $3, sources = $4::jsonb,
           verification = $5::jsonb
         where id = $1 and status = 'pending'`,
        [
          messageId,
          result.answer,
          result.confidence,
          JSON.stringify(result.sources),
          result.verification ? JSON.stringify(result.verification) : null,
        ],
      );
    } catch (err) {
      logger.error({ err, messageId }, 'échec de la réponse de l’assistant');
      try {
        await db.query(`update messages set content = $2, status = 'error' where id = $1 and status = 'pending'`, [
          messageId,
          err instanceof AiQuotaError ? QUOTA_MESSAGE : ERROR_MESSAGE,
        ]);
      } catch (dbErr) {
        logger.error({ err: dbErr, messageId }, 'message de l’assistant non marqué en erreur');
      }
    }
  }

  router.get(
    '/chats',
    asyncHandler(async (req, res) => {
      const { etude_id, sub } = sessionOf(req);
      const { dossier_id } = listChatsQuery.parse(req.query);
      if (dossier_id) await assertDossierInEtude(db, dossier_id, etude_id);
      // Titre : la première question ; seules les conversations où une question a été posée.
      const rows = await db.query(
        `select c.id, c.dossier_id, c.created_at,
                (select m.content from messages m
                 where m.chat_id = c.id and m.role = 'user' order by m.created_at limit 1) as titre,
                (select max(m.created_at) from messages m where m.chat_id = c.id) as derniere_activite
         from chats c
         where c.etude_id = $1 and c.user_id = $2
           and c.dossier_id is not distinct from $3
           and exists (select 1 from messages m where m.chat_id = c.id and m.role = 'user')
         order by derniere_activite desc
         limit $4`,
        [etude_id, sub, dossier_id ?? null, HISTORY_LIMIT],
      );
      res.json(rows);
    }),
  );

  router.put(
    '/chats',
    asyncHandler(async (req, res) => {
      const { etude_id, sub } = sessionOf(req);
      const { dossier_id } = createChatBody.parse(req.body);
      if (dossier_id) await assertDossierInEtude(db, dossier_id, etude_id);
      const [chat] = await db.query(
        `insert into chats (etude_id, user_id, dossier_id) values ($1, $2, $3)
         returning id, dossier_id, created_at`,
        [etude_id, sub, dossier_id ?? null],
      );
      res.status(201).json(chat);
    }),
  );

  router.post(
    '/chats/:id/messages',
    asyncHandler(async (req, res) => {
      const { etude_id, sub } = sessionOf(req);
      const { id } = uuidParam.parse(req.params);
      const { content } = postMessageBody.parse(req.body);
      const chat = await findChat(id, etude_id, sub);
      // Une seule instruction : la question et sa réponse en attente existent ensemble ou pas du
      // tout, avec le même `created_at` (l'ordre de lecture les départage par rôle).
      const rows = await db.query<MessageRow>(
        `with question as (
           insert into messages (chat_id, role, content) values ($1, 'user', $2) returning ${MESSAGE_COLUMNS}
         ), reponse as (
           insert into messages (chat_id, role, status) values ($1, 'assistant', 'pending') returning ${MESSAGE_COLUMNS}
         )
         select ${MESSAGE_COLUMNS} from question union all select ${MESSAGE_COLUMNS} from reponse`,
        [chat.id, content],
      );
      const userMessage = rows.find((m) => m.role === 'user');
      const assistantMessage = rows.find((m) => m.role === 'assistant');
      if (!userMessage || !assistantMessage) throw new Error('Insertion des messages incomplète');
      void answerInBackground(assistantMessage.id, content, etude_id, chat.dossier_id);
      res.status(201).json({ user_message: userMessage, assistant_message: assistantMessage });
    }),
  );

  router.get(
    '/chats/:id/messages',
    asyncHandler(async (req, res) => {
      const { etude_id, sub } = sessionOf(req);
      const { id } = uuidParam.parse(req.params);
      await findChat(id, etude_id, sub);
      // Une réponse restée `pending` au-delà du délai de l'IA ne viendra plus (back arrêté pendant
      // la rédaction) : elle passe en erreur, sinon le front l'attendrait sans fin.
      await db.query(
        `update messages set status = 'error', content = $2
         where chat_id = $1 and status = 'pending' and created_at < now() - make_interval(secs => $3)`,
        [id, INTERRUPTED_MESSAGE, (aiTimeoutMs + STALE_MARGIN_MS) / 1000],
      );
      // `message_role` est une énumération ('user', 'assistant') : l'ordre croissant met la
      // question avant sa réponse.
      const rows = await db.query(
        `select ${MESSAGE_COLUMNS} from messages where chat_id = $1 order by created_at, role`,
        [id],
      );
      res.json(rows);
    }),
  );

  return router;
}
