import type { ErrorRequestHandler, RequestHandler } from 'express';
import { ZodError } from 'zod';

export class HttpError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

export const notFound = (what = 'Ressource') => new HttpError(404, `${what} introuvable`);

/** Enveloppe un handler async pour que ses erreurs atteignent le middleware d'erreur. */
export const asyncHandler =
  (handler: RequestHandler): RequestHandler =>
  (req, res, next) =>
    Promise.resolve(handler(req, res, next)).catch(next);

/** Une route inconnue sous le préfixe de l'API répond en JSON, comme les autres erreurs. */
export const unknownRoute: RequestHandler = (_req, _res, next) => next(notFound('Route'));

/** Les refus du lecteur de corps d'express (JSON malformé, corps trop gros) : des 4xx. */
const BODY_ERRORS: Record<string, string> = {
  'entity.parse.failed': 'Corps JSON malformé',
  'entity.too.large': 'Corps trop volumineux',
};

function bodyError(err: unknown): { status: number; message: string } | null {
  if (typeof err !== 'object' || err === null || !('type' in err) || !('status' in err)) return null;
  const { type, status } = err;
  if (typeof type !== 'string' || typeof status !== 'number') return null;
  const message = BODY_ERRORS[type];
  return message ? { status, message } : null;
}

export const errorHandler: ErrorRequestHandler = (err, req, res, _next) => {
  if (err instanceof ZodError) {
    res.status(400).json({ error: 'Requête invalide', details: err.issues });
    return;
  }
  if (err instanceof HttpError) {
    res.status(err.status).json({ error: err.message });
    return;
  }
  const body = bodyError(err);
  if (body) {
    res.status(body.status).json({ error: body.message });
    return;
  }
  req.log?.error({ err }, 'erreur non gérée');
  res.status(500).json({ error: 'Erreur interne' });
};
