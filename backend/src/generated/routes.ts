import { Router } from 'express';
import { z } from 'zod';
import { sessionOf } from '../auth/middleware';
import type { Db } from '../db';
import { assertDossierInEtude } from '../dossiers/access';
import { asyncHandler, HttpError, notFound } from '../http/errors';
import { uuidParam } from '../http/params';
import { type DossierFiche, findTemplate, parisIsoDate, renderTemplate, TEMPLATES } from './templates';

const createBody = z.object({
  project_id: z.string().uuid(),
  gabarit: z.string().min(1),
});

const slugify = (s: string) =>
  s
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/[^a-zA-Z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
    .toLowerCase();

export function generatedRouter(db: Db, now: () => Date = () => new Date()): Router {
  const router = Router();

  router.get('/generated-documents/templates', (_req, res) => {
    res.json(TEMPLATES.map(({ id, titre, description }) => ({ id, titre, description })));
  });

  router.get(
    '/generated-documents/project/:id',
    asyncHandler(async (req, res) => {
      const { etude_id } = sessionOf(req);
      const { id } = uuidParam.parse(req.params);
      await assertDossierInEtude(db, id, etude_id);
      const rows = await db.query(
        `select id, gabarit, nom_fichier, created_at from documents_generes
         where dossier_id = $1 order by created_at desc`,
        [id],
      );
      res.json(rows);
    }),
  );

  router.post(
    '/generated-documents',
    asyncHandler(async (req, res) => {
      const { etude_id, sub } = sessionOf(req);
      const { project_id, gabarit } = createBody.parse(req.body);
      const template = findTemplate(gabarit);
      if (!template) throw new HttpError(400, `Gabarit inconnu : ${gabarit}`);
      const [fiche] = await db.query<DossierFiche>(
        `select nom, debiteur, procedure, tribunal, numero_repertoire,
                to_char(date_ouverture, 'YYYY-MM-DD') as date_ouverture
         from dossiers where id = $1 and etude_id = $2`,
        [project_id, etude_id],
      );
      if (!fiche) throw notFound('Dossier');
      const today = now();
      const contenu = renderTemplate(template, fiche, today);
      const nomFichier = `${slugify(template.titre)}-${slugify(fiche.nom)}-${parisIsoDate(today)}.md`;
      const [row] = await db.query(
        `insert into documents_generes (dossier_id, gabarit, nom_fichier, contenu, created_by)
         values ($1, $2, $3, $4, $5)
         returning id, gabarit, nom_fichier, created_at`,
        [project_id, template.id, nomFichier, contenu, sub],
      );
      res.status(201).json(row);
    }),
  );

  router.get(
    '/generated-documents/:id/file',
    asyncHandler(async (req, res) => {
      const { etude_id } = sessionOf(req);
      const { id } = uuidParam.parse(req.params);
      const [doc] = await db.query<{ nom_fichier: string; contenu: string }>(
        `select g.nom_fichier, g.contenu
         from documents_generes g join dossiers d on d.id = g.dossier_id
         where g.id = $1 and d.etude_id = $2`,
        [id, etude_id],
      );
      if (!doc) throw notFound('Document généré');
      res.type('text/markdown; charset=utf-8');
      res.setHeader('Content-Disposition', `attachment; filename*=UTF-8''${encodeURIComponent(doc.nom_fichier)}`);
      res.send(doc.contenu);
    }),
  );

  return router;
}
