/** Préfixe des liens internes vers une source de la réponse : « #source-2 » ouvre la source [2]. */
export const LIEN_SOURCE = "#source-";

/**
 * Transforme les renvois « [n] » d'une réponse en liens Markdown vers la source n, pour qu'un clic
 * ouvre la pièce citée. Un numéro sans source (hors liste) reste du texte ; un lien Markdown déjà
 * écrit (« [texte](adresse) ») n'est pas touché.
 */
export function renvoisCliquables(texte: string, nombreDeSources: number): string {
  return texte.replace(/\[(\d+)\](?!\()/g, (renvoi, numero: string) => {
    const n = Number(numero);
    return n >= 1 && n <= nombreDeSources ? `[\\[${n}\\]](${LIEN_SOURCE}${n})` : renvoi;
  });
}

/** Le numéro de source d'un lien produit par `renvoisCliquables`, sinon null. */
export function numeroDeSource(href: string | undefined): number | null {
  if (!href?.startsWith(LIEN_SOURCE)) return null;
  const n = Number(href.slice(LIEN_SOURCE.length));
  return Number.isInteger(n) && n >= 1 ? n : null;
}
