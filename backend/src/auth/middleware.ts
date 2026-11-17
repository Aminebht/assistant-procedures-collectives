import type { RequestHandler } from 'express';
import { HttpError } from '../http/errors';
import { type Session, verifySession } from './tokens';

declare global {
  // eslint-disable-next-line @typescript-eslint/no-namespace
  namespace Express {
    interface Request {
      session?: Session;
    }
  }
}

export function requireAuth(secret: string): RequestHandler {
  return (req, _res, next) => {
    const header = req.header('authorization') ?? '';
    const [scheme, token] = header.split(' ');
    const session = scheme === 'Bearer' && token ? verifySession(token, secret) : null;
    if (!session) {
      next(new HttpError(401, 'Non authentifié'));
      return;
    }
    req.session = session;
    next();
  };
}

/** La session posée par `requireAuth`. */
export function sessionOf(req: Express.Request): Session {
  if (!req.session) throw new HttpError(401, 'Non authentifié');
  return req.session;
}
