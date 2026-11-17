/**
 * Générateur minimal à gabarit : un gabarit Markdown dont les {{champs}} sont remplis avec la
 * fiche du dossier. Volontairement simple ; il ne lit aucune pièce.
 */

export interface DossierFiche {
  nom: string;
  debiteur: string;
  procedure: string;
  tribunal: string;
  numero_repertoire: string;
  date_ouverture: string;
}

export interface Template {
  id: string;
  titre: string;
  description: string;
  corps: string;
}

export const PROCEDURE_LABELS: Record<string, string> = {
  sauvegarde: 'sauvegarde',
  sauvegarde_acceleree: 'sauvegarde accélérée',
  redressement_judiciaire: 'redressement judiciaire',
  liquidation_judiciaire: 'liquidation judiciaire',
  plan_de_cession: 'plan de cession',
};

export const TEMPLATES: Template[] = [
  {
    id: 'fiche_synthese',
    titre: 'Fiche de synthèse',
    description: 'Les informations clés du dossier sur une page.',
    corps: `# Fiche de synthèse — {{nom}}

| | |
|---|---|
| Débiteur | {{debiteur}} |
| Procédure | {{procedure}} |
| Tribunal | {{tribunal}} |
| Date d'ouverture | {{date_ouverture}} |
| Répertoire | n° {{numero_repertoire}} |

Établie le {{aujourdhui}}.
`,
  },
  {
    id: 'courrier_creancier',
    titre: 'Courrier d’information au créancier',
    description: 'Lettre type rappelant le délai de déclaration des créances.',
    corps: `# Courrier d’information au créancier

Objet : {{debiteur}} — {{procedure}}

Madame, Monsieur,

Par jugement du {{date_ouverture}}, le {{tribunal}} a ouvert une procédure de {{procedure}} à
l’égard de {{debiteur}} (répertoire n° {{numero_repertoire}}).

Nous vous invitons à déclarer votre créance dans le délai légal, accompagnée des pièces
justificatives.

Veuillez agréer, Madame, Monsieur, nos salutations distinguées.

Le {{aujourdhui}}.
`,
  },
];

export function findTemplate(id: string): Template | undefined {
  return TEMPLATES.find((t) => t.id === id);
}

/** Le jour à Paris, en AAAA-MM-JJ : une génération à 0 h 30 porte la date du jour qui commence. */
const parisDay = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Paris' });
export const parisIsoDate = (date: Date) => parisDay.format(date);

const formatDate = (iso: string) => {
  const [y, m, d] = iso.split('-');
  return `${d}/${m}/${y}`;
};

export function renderTemplate(template: Template, fiche: DossierFiche, today: Date): string {
  const values: Record<string, string> = {
    nom: fiche.nom,
    debiteur: fiche.debiteur,
    procedure: PROCEDURE_LABELS[fiche.procedure] ?? fiche.procedure,
    tribunal: fiche.tribunal,
    numero_repertoire: fiche.numero_repertoire,
    date_ouverture: formatDate(fiche.date_ouverture),
    aujourdhui: formatDate(parisIsoDate(today)),
  };
  return template.corps.replace(/\{\{(\w+)\}\}/g, (match, key: string) => values[key] ?? match);
}
