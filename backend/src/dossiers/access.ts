import type { Db } from '../db';
import { notFound } from '../http/errors';

/**
 * Vérifie que le dossier appartient à l'étude. Un dossier d'une autre étude répond 404,
 * comme un dossier inexistant : on ne révèle pas son existence.
 */
export async function assertDossierInEtude(db: Db, dossierId: string, etudeId: string): Promise<void> {
  const rows = await db.query('select 1 from dossiers where id = $1 and etude_id = $2', [dossierId, etudeId]);
  if (rows.length === 0) throw notFound('Dossier');
}
