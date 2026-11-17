import { Router } from 'express';
import { z } from 'zod';
import { sessionOf } from '../auth/middleware';
import type { Db } from '../db';
import { assertDossierInEtude } from '../dossiers/access';
import { asyncHandler, HttpError } from '../http/errors';

/** Un jour du calendrier : `2026-02-30` est refusé ici (400), pas par Postgres (500). */
const isoDate = z
  .string()
  .regex(/^\d{4}-\d{2}-\d{2}$/, 'format AAAA-MM-JJ attendu')
  .refine((s) => {
    const day = new Date(`${s}T00:00:00Z`);
    return !Number.isNaN(day.getTime()) && day.toISOString().startsWith(s);
  }, 'date inexistante');
const hhmm = z.string().regex(/^([01]\d|2[0-3]):[0-5]\d$/, 'format HH:MM attendu');

const listQuery = z.object({ from: isoDate, to: isoDate });

const createBody = z.object({
  sujet: z.string().trim().min(1).max(200),
  date: isoDate,
  debut: hhmm,
  fin: hhmm,
  lien: z.string().url().optional().or(z.literal('').transform(() => undefined)),
  dossier_id: z.string().uuid().nullish(),
});

interface ReunionRow {
  id: string;
  sujet: string;
  debut: string;
  fin: string;
  lien: string | null;
  dossier_id: string | null;
  dossier_nom: string | null;
}

const REUNION_SELECT = `
  select r.id, r.sujet, r.debut, r.fin, r.lien, d.id as dossier_id, d.nom as dossier_nom
  from reunions r left join dossiers d on d.id = r.dossier_id`;

const toReunion = ({ dossier_id, dossier_nom, ...r }: ReunionRow) => ({
  ...r,
  dossier: dossier_id && dossier_nom ? { id: dossier_id, nom: dossier_nom } : null,
});

export function meetingsRouter(db: Db): Router {
  const router = Router();

  router.get(
    '/meetings',
    asyncHandler(async (req, res) => {
      const { etude_id } = sessionOf(req);
      const { from, to } = listQuery.parse(req.query);
      // Les bornes sont des jours calendaires à Paris, `to` inclus.
      const rows = await db.query<ReunionRow>(
        `${REUNION_SELECT}
         where r.etude_id = $1
           and r.debut >= ($2::date)::timestamp at time zone 'Europe/Paris'
           and r.debut < ($3::date + 1)::timestamp at time zone 'Europe/Paris'
         order by r.debut`,
        [etude_id, from, to],
      );
      res.json(rows.map(toReunion));
    }),
  );

  router.post(
    '/meetings',
    asyncHandler(async (req, res) => {
      const { etude_id, sub } = sessionOf(req);
      const body = createBody.parse(req.body);
      if (body.fin <= body.debut) throw new HttpError(400, 'La fin doit suivre le début');
      if (body.dossier_id) await assertDossierInEtude(db, body.dossier_id, etude_id);
      const [created] = await db.query<{ id: string }>(
        `insert into reunions (etude_id, dossier_id, sujet, debut, fin, lien, created_by)
         values ($1, $2, $3,
                 ($4::date + $5::time) at time zone 'Europe/Paris',
                 ($4::date + $6::time) at time zone 'Europe/Paris',
                 $7, $8)
         returning id`,
        [etude_id, body.dossier_id ?? null, body.sujet, body.date, body.debut, body.fin, body.lien ?? null, sub],
      );
      const [row] = await db.query<ReunionRow>(`${REUNION_SELECT} where r.id = $1`, [created?.id]);
      if (!row) throw new HttpError(500, 'Réunion introuvable après création');
      res.status(201).json(toReunion(row));
    }),
  );

  return router;
}
