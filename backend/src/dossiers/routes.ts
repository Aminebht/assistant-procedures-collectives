import { Router } from 'express';
import { z } from 'zod';
import { sessionOf } from '../auth/middleware';
import type { Db } from '../db';
import { asyncHandler, notFound } from '../http/errors';
import { uuidParam } from '../http/params';
import { assertDossierInEtude } from './access';

const listQuery = z.object({
  archived: z.enum(['true', 'false']).default('false'),
});

const DOSSIER_SELECT = `
  select d.id, d.nom, d.debiteur, d.procedure, d.tribunal, d.numero_repertoire,
         to_char(d.date_ouverture, 'YYYY-MM-DD') as date_ouverture,
         to_char(d.date_publication_bodacc, 'YYYY-MM-DD') as date_publication_bodacc,
         (select count(*)::int from documents doc where doc.dossier_id = d.id) as documents_count,
         d.created_at, d.archived_at is not null as archived
  from dossiers d`;

export function dossiersRouter(db: Db): Router {
  const router = Router();

  router.get(
    '/projects',
    asyncHandler(async (req, res) => {
      const { etude_id } = sessionOf(req);
      const { archived } = listQuery.parse(req.query);
      const rows = await db.query(
        `${DOSSIER_SELECT} where d.etude_id = $1 and (d.archived_at is not null) = $2 order by d.nom`,
        [etude_id, archived === 'true'],
      );
      res.json(rows);
    }),
  );

  router.get(
    '/projects/:id',
    asyncHandler(async (req, res) => {
      const { etude_id } = sessionOf(req);
      const { id } = uuidParam.parse(req.params);
      const [row] = await db.query(`${DOSSIER_SELECT} where d.id = $1 and d.etude_id = $2`, [id, etude_id]);
      if (!row) throw notFound('Dossier');
      res.json(row);
    }),
  );

  router.get(
    '/folders/project/:id',
    asyncHandler(async (req, res) => {
      const { etude_id } = sessionOf(req);
      const { id } = uuidParam.parse(req.params);
      await assertDossierInEtude(db, id, etude_id);
      res.json(await db.query('select id, parent_id, nom from folders where dossier_id = $1 order by nom', [id]));
    }),
  );

  return router;
}
