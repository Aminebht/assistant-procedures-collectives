import type { Procedure } from "./schemas";

export const PROCEDURE_LABELS: Record<Procedure, string> = {
  sauvegarde: "Sauvegarde",
  sauvegarde_acceleree: "Sauvegarde accélérée",
  redressement_judiciaire: "Redressement judiciaire",
  liquidation_judiciaire: "Liquidation judiciaire",
  plan_de_cession: "Plan de cession",
};

const TYPE_PIECE_LABELS: Record<string, string> = {
  annonce_bodacc: "Annonce BODACC",
  jugement: "Jugement",
  requete: "Requête",
  comptes_annuels: "Comptes annuels",
  bail: "Bail",
  avenant: "Avenant",
  contrat_de_pret: "Contrat de prêt",
  tableau_amortissement: "Tableau d'amortissement",
  declaration_de_creance: "Déclaration de créance",
  etat_du_passif: "État du passif",
  offre_de_reprise: "Offre de reprise",
  rapport: "Rapport",
  compte_rendu: "Compte rendu",
  communique: "Communiqué",
};

export const typePieceLabel = (type: string) => TYPE_PIECE_LABELS[type] ?? type;
