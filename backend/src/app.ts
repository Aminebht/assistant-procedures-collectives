import express from 'express';
import pinoHttp from 'pino-http';
import { requireAuth } from './auth/middleware';
import { loginRouter, usersRouter } from './auth/routes';
import type { AiClient } from './chats/aiClient';
import { chatsRouter } from './chats/routes';
import type { Db } from './db';
import { documentsRouter } from './documents/routes';
import { dossiersRouter } from './dossiers/routes';
import { generatedRouter } from './generated/routes';
import { errorHandler, unknownRoute } from './http/errors';
import type { Logger } from './logger';
import { meetingsRouter } from './meetings/routes';

export interface AppDeps {
  db: Db;
  ai: AiClient;
  logger: Logger;
  jwtSecret: string;
  corpusDir: string;
  /** Attente maximale d'une réponse de l'IA (`AI_TIMEOUT_MS`). */
  aiTimeoutMs?: number;
}

export function createApp({ db, ai, logger, jwtSecret, corpusDir, aiTimeoutMs }: AppDeps) {
  const app = express();
  app.use(express.json({ limit: '1mb' }));
  app.use(pinoHttp({ logger, autoLogging: { ignore: (req) => req.url === '/health' } }));

  app.get('/health', (_req, res) => {
    res.json({ status: 'ok' });
  });

  const api = express.Router();
  api.use(loginRouter(db, jwtSecret));
  api.use(requireAuth(jwtSecret));
  api.use(usersRouter(db));
  api.use(dossiersRouter(db));
  api.use(documentsRouter(db, corpusDir));
  api.use(generatedRouter(db));
  api.use(meetingsRouter(db));
  api.use(chatsRouter(db, ai, logger, aiTimeoutMs));
  api.use(unknownRoute);

  app.use('/api/v1', api);
  app.use(errorHandler);
  return app;
}
