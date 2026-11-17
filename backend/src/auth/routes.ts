import { Router } from 'express';
import { z } from 'zod';
import type { Db } from '../db';
import { asyncHandler, HttpError, notFound } from '../http/errors';
import { sessionOf } from './middleware';
import { signSession } from './tokens';

const loginBody = z.object({
  email: z.string().email(),
  password: z.string().min(1),
});

interface UserRow {
  id: string;
  email: string;
  prenom: string;
  nom: string;
  etude_id: string;
  etude_nom: string;
  etude_slug: string;
}

const USER_SELECT = `
  select u.id, u.email, u.prenom, u.nom, e.id as etude_id, e.nom as etude_nom, e.slug as etude_slug
  from users u join etudes e on e.id = u.etude_id`;

const toUser = (row: UserRow) => ({
  id: row.id,
  email: row.email,
  prenom: row.prenom,
  nom: row.nom,
  etude: { id: row.etude_id, nom: row.etude_nom, slug: row.etude_slug },
});

/** Routes publiques : la connexion. */
export function loginRouter(db: Db, jwtSecret: string): Router {
  const router = Router();
  router.post(
    '/auth/login',
    asyncHandler(async (req, res) => {
      const { email, password } = loginBody.parse(req.body);
      // Le mot de passe est vérifié par pgcrypto : le hash ne quitte jamais la base.
      const [row] = await db.query<UserRow>(
        `${USER_SELECT} where lower(u.email) = lower($1) and u.password_hash = crypt($2, u.password_hash)`,
        [email, password],
      );
      if (!row) throw new HttpError(401, 'E-mail ou mot de passe incorrect');
      const token = signSession({ sub: row.id, etude_id: row.etude_id }, jwtSecret);
      res.json({ token, user: toUser(row) });
    }),
  );
  return router;
}

export function usersRouter(db: Db): Router {
  const router = Router();
  router.get(
    '/users/me',
    asyncHandler(async (req, res) => {
      const { sub } = sessionOf(req);
      const [row] = await db.query<UserRow>(`${USER_SELECT} where u.id = $1`, [sub]);
      if (!row) throw notFound('Utilisateur');
      res.json(toUser(row));
    }),
  );
  return router;
}
