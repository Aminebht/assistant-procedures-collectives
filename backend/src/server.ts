import { createApp } from './app';
import { createAiClient } from './chats/aiClient';
import { loadConfig } from './config';
import { createDb } from './db';
import { createLogger } from './logger';

const config = loadConfig();
const logger = createLogger(config.LOG_LEVEL);
const db = createDb(config.DATABASE_URL);
const ai = createAiClient(config.AI_BACKEND_URL, config.INTERNAL_TOKEN, config.AI_TIMEOUT_MS);

const app = createApp({
  db,
  ai,
  logger,
  jwtSecret: config.JWT_SECRET,
  corpusDir: config.CORPUS_DIR,
  aiTimeoutMs: config.AI_TIMEOUT_MS,
});

const server = app.listen(config.BACKEND_PORT, () => {
  logger.info(`backend sur http://localhost:${config.BACKEND_PORT}`);
});

for (const signal of ['SIGINT', 'SIGTERM'] as const) {
  process.on(signal, () => {
    server.close(() => void db.close().then(() => process.exit(0)));
  });
}
