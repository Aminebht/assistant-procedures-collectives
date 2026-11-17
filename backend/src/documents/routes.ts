import path from 'node:path';
import { Router } from 'express';
import { sessionOf } from '../auth/middleware';
import type { Db } from '../db';
import { assertDossierInEtude } from '../dossiers/access';
import { asyncHandler, notFound } from '../http/errors';
import { uuidParam } from '../http/params';

export function documentsRouter(db: Db, corpusDir: string): Router {
  const router = Router();

  router.get(
    '/documents/project/:id',
    asyncHandler(async (req, res) => {
      const { etude_id } = sessionOf(req);
      const { id } = uuidParam.parse(req.params);
      await assertDossierInEtude(db, id, etude_id);
      const rows = await db.query(
        `select id, folder_id, nom_fichier, type_piece, pages, taille_octets, created_at
         from documents where dossier_id = $1 order by nom_fichier`,
        [id],
      );
      res.json(rows);
    }),
  );

  router.get(
    '/documents/:id/file',
    asyncHandler(async (req, res) => {
      const { etude_id } = sessionOf(req);
      const { id } = uuidParam.parse(req.params);
      const [doc] = await db.query<{ nom_fichier: string; chemin: string }>(
        `select doc.nom_fichier, doc.chemin
         from documents doc join dossiers d on d.id = doc.dossier_id
         where doc.id = $1 and d.etude_id = $2`,
        [id, etude_id],
      );
      if (!doc) throw notFound('Document');
      const root = path.resolve(corpusDir);
      const file = path.resolve(root, doc.chemin);
      if (!file.startsWith(root + path.sep)) throw notFound('Document');
      res.type('application/pdf');
      res.setHeader('Content-Disposition', `inline; filename*=UTF-8''${encodeURIComponent(doc.nom_fichier)}`);
      res.sendFile(file, (err) => {
        if (err && !res.headersSent) res.status(404).json({ error: 'Fichier introuvable' });
      });
    }),
  );

  return router;
}
