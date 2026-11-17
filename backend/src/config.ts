import path from 'node:path';
import { z } from 'zod';

const envSchema = z.object({
  BACKEND_PORT: z.coerce.number().int().positive().default(4000),
  DATABASE_URL: z.string().url().default('postgres://apc:apc@localhost:55432/apc'),
  JWT_SECRET: z.string().min(16),
  AI_BACKEND_URL: z.string().url().default('http://localhost:8100'),
  INTERNAL_TOKEN: z.string().min(8),
  // Attente maximale d'une réponse de l'IA. L'ai-backend s'arrête de lui-même avant (200 s,
  // quotas compris) : ne pas descendre sous 240 s.
  AI_TIMEOUT_MS: z.coerce.number().int().positive().default(240_000),
  // Relatif au dossier backend, d'où le service est lancé.
  CORPUS_DIR: z.string().default(path.resolve(process.cwd(), '../corpus/pdf')),
  LOG_LEVEL: z.enum(['fatal', 'error', 'warn', 'info', 'debug', 'trace', 'silent']).default('info'),
});

export type Config = z.infer<typeof envSchema>;

export function loadConfig(env: NodeJS.ProcessEnv = process.env): Config {
  const parsed = envSchema.safeParse(env);
  if (!parsed.success) {
    const details = parsed.error.issues.map((i) => `${i.path.join('.')}: ${i.message}`).join(', ');
    throw new Error(`Configuration invalide (${details}). Voir .env.example à la racine.`);
  }
  return parsed.data;
}
