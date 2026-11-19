"""Accès aux données de la plateforme (dossiers, créances, baux, prêts, pages des pièces),
toujours cloisonné à une étude.

Les identifiants viennent de l'appelant : un identifiant qui n'est pas un UUID ne trouve rien
(None ou liste vide), au lieu de faire échouer la requête Postgres.
"""

import unicodedata
import uuid
from datetime import date
from decimal import Decimal

import pymupdf
from pydantic import BaseModel

from app.config import get_settings
from app.db import connect
from app.retrieval.chunking import page_text


class Dossier(BaseModel):
    id: str
    nom: str
    debiteur: str
    siren: str | None
    procedure: str
    tribunal: str
    date_ouverture: date
    date_publication_bodacc: date | None
    numero_repertoire: str


class Creance(BaseModel):
    creancier: str
    nature: str
    montant_declare: Decimal
    date_declaration: date
    document_id: str | None
    nom_fichier: str | None = None


class Bail(BaseModel):
    lot: str
    adresse: str
    bailleur: str
    preneur: str
    sous_locataire: str | None
    loyer_initial: Decimal
    # Loyer en vigueur : celui du dernier avenant entré en vigueur, sinon celui du bail.
    loyer_actuel: Decimal
    date_effet: date
    document_id: str | None
    nom_fichier: str | None
    avenant_date_effet: date | None
    avenant_document_id: str | None
    avenant_nom_fichier: str | None


class Pret(BaseModel):
    banque: str
    montant_initial: Decimal
    taux_annuel: Decimal
    duree_mois: int
    date_debut: date
    date_fin: date
    echeance: Decimal
    periodicite: str
    document_id: str | None
    nom_fichier: str | None


_DOSSIER = """select id::text, nom, debiteur, siren, procedure::text, tribunal, date_ouverture,
                     date_publication_bodacc, numero_repertoire
              from dossiers where etude_id = %s"""


def is_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True


def list_dossiers(etude_id: str) -> list[Dossier]:
    """Dossiers en cours de l'étude (les dossiers archivés n'y sont pas)."""
    if not is_uuid(etude_id):
        return []
    with connect() as conn:
        rows = conn.execute(
            f"{_DOSSIER} and archived_at is null order by nom", (etude_id,)
        ).fetchall()
    return [Dossier(**row) for row in rows]


def get_dossier(etude_id: str, dossier_id: str) -> Dossier | None:
    """Un dossier de l'étude, archivé ou non, comme ses créances et ses pièces."""
    if not (is_uuid(etude_id) and is_uuid(dossier_id)):
        return None
    with connect() as conn:
        row = conn.execute(f"{_DOSSIER} and id = %s", (etude_id, dossier_id)).fetchone()
    return Dossier(**row) if row else None


def list_creances(etude_id: str, dossier_id: str) -> list[Creance]:
    if not (is_uuid(etude_id) and is_uuid(dossier_id)):
        return []
    with connect() as conn:
        rows = conn.execute(
            """select c.creancier, c.nature, c.montant_declare, c.date_declaration,
                      c.document_id::text, doc.nom_fichier
               from creances c join dossiers d on d.id = c.dossier_id
               left join documents doc on doc.id = c.document_id
               where d.etude_id = %s and c.dossier_id = %s
               order by c.date_declaration, c.creancier""",
            (etude_id, dossier_id),
        ).fetchall()
    return [Creance(**row) for row in rows]


def list_baux(etude_id: str, dossier_id: str, au: date | None = None) -> list[Bail]:
    """Baux du dossier, avec le loyer en vigueur à la date `au` (aujourd'hui par défaut) : le
    dernier avenant dont la date d'effet est passée remplace le loyer du bail."""
    if not (is_uuid(etude_id) and is_uuid(dossier_id)):
        return []
    with connect() as conn:
        rows = conn.execute(
            """select b.lot, b.adresse, b.bailleur, b.preneur, b.sous_locataire,
                      b.loyer_annuel_ht as loyer_initial,
                      coalesce(av.nouveau_loyer_annuel_ht, b.loyer_annuel_ht) as loyer_actuel,
                      b.date_effet, b.document_id::text, doc.nom_fichier,
                      av.date_effet as avenant_date_effet,
                      av.document_id::text as avenant_document_id,
                      avdoc.nom_fichier as avenant_nom_fichier
               from baux b
               join dossiers d on d.id = b.dossier_id
               left join documents doc on doc.id = b.document_id
               left join lateral (
                 select a.* from avenants_bail a
                 where a.bail_id = b.id and a.date_effet <= coalesce(%s, current_date)
                 order by a.date_effet desc limit 1
               ) av on true
               left join documents avdoc on avdoc.id = av.document_id
               where d.etude_id = %s and b.dossier_id = %s
               order by length(b.lot), b.lot""",
            (au, etude_id, dossier_id),
        ).fetchall()
    return [Bail(**row) for row in rows]


def list_prets(etude_id: str, dossier_id: str) -> list[Pret]:
    if not (is_uuid(etude_id) and is_uuid(dossier_id)):
        return []
    with connect() as conn:
        rows = conn.execute(
            """select p.banque, p.montant_initial, p.taux_annuel, p.duree_mois, p.date_debut,
                      p.date_fin, p.echeance, p.periodicite, p.document_id::text, doc.nom_fichier
               from prets p join dossiers d on d.id = p.dossier_id
               left join documents doc on doc.id = p.document_id
               where d.etude_id = %s and p.dossier_id = %s
               order by p.date_debut, p.banque""",
            (etude_id, dossier_id),
        ).fetchall()
    return [Pret(**row) for row in rows]


# Types de pièces de la plateforme (enum Postgres `type_piece`).
TYPES_PIECE = (
    "annonce_bodacc", "jugement", "requete", "comptes_annuels", "bail", "avenant",
    "contrat_de_pret", "tableau_amortissement", "declaration_de_creance", "etat_du_passif",
    "offre_de_reprise", "rapport", "compte_rendu", "communique",
)  # fmt: skip
PROCEDURES = (
    "sauvegarde", "sauvegarde_acceleree", "redressement_judiciaire", "liquidation_judiciaire",
    "plan_de_cession",
)  # fmt: skip


class DeclarationPortefeuille(BaseModel):
    dossier_id: str
    dossier: str
    creancier: str
    nature: str
    montant_declare: Decimal
    date_declaration: date
    document_id: str | None
    nom_fichier: str | None


class DossierPortefeuille(BaseModel):
    id: str
    nom: str
    debiteur: str
    procedure: str
    tribunal: str
    date_ouverture: date
    date_publication_bodacc: date | None
    nb_pieces: int


class DeclarationTardive(DeclarationPortefeuille):
    date_publication_bodacc: date
    date_limite: date


def _plie(texte: str) -> str:
    texte = unicodedata.normalize("NFKD", texte.lower())
    return "".join(c for c in texte if not unicodedata.combining(c))


def portfolio_claims(
    etude_id: str,
    creancier: str | None = None,
    nature: str | None = None,
    montant_min: Decimal | None = None,
) -> list[DeclarationPortefeuille]:
    """Les déclarations de créance de tous les dossiers actifs de l'étude, filtrées au besoin
    (créancier : sans casse ni accents, sur une partie du nom)."""
    if not is_uuid(etude_id):
        return []
    with connect() as conn:
        rows = conn.execute(
            """select d.id::text as dossier_id, d.nom as dossier, c.creancier, c.nature,
                      c.montant_declare, c.date_declaration, c.document_id::text, doc.nom_fichier
               from creances c join dossiers d on d.id = c.dossier_id
               left join documents doc on doc.id = c.document_id
               where d.etude_id = %s and d.archived_at is null
               order by d.nom, c.montant_declare desc""",
            (etude_id,),
        ).fetchall()
    lignes = [DeclarationPortefeuille(**row) for row in rows]
    if creancier:
        lignes = [ligne for ligne in lignes if _plie(creancier) in _plie(ligne.creancier)]
    if nature:
        lignes = [ligne for ligne in lignes if ligne.nature == nature]
    if montant_min is not None:
        lignes = [ligne for ligne in lignes if ligne.montant_declare >= montant_min]
    return lignes


def portfolio_dossiers(etude_id: str) -> list[DossierPortefeuille]:
    """Les dossiers actifs de l'étude, avec leur nombre de pièces."""
    if not is_uuid(etude_id):
        return []
    with connect() as conn:
        rows = conn.execute(
            """select d.id::text, d.nom, d.debiteur, d.procedure::text, d.tribunal,
                      d.date_ouverture, d.date_publication_bodacc,
                      (select count(*) from documents doc where doc.dossier_id = d.id) as nb_pieces
               from dossiers d where d.etude_id = %s and d.archived_at is null
               order by d.nom""",
            (etude_id,),
        ).fetchall()
    return [DossierPortefeuille(**row) for row in rows]


def late_declarations(etude_id: str, delai_mois: int = 2) -> list[DeclarationTardive]:
    """Déclarations faites après le délai de droit commun : `delai_mois` après la publication
    au BODACC du jugement d'ouverture. Un signal à vérifier, pas une décision juridique
    (créanciers hors de France, relevé de forclusion…)."""
    if not is_uuid(etude_id):
        return []
    with connect() as conn:
        rows = conn.execute(
            """with declarations as (
                 select d.id::text as dossier_id, d.nom as dossier, c.creancier, c.nature,
                        c.montant_declare, c.date_declaration, c.document_id::text,
                        doc.nom_fichier, d.date_publication_bodacc,
                        (d.date_publication_bodacc + make_interval(months => %s))::date
                          as date_limite
                 from creances c join dossiers d on d.id = c.dossier_id
                 left join documents doc on doc.id = c.document_id
                 where d.etude_id = %s and d.archived_at is null
                   and d.date_publication_bodacc is not null
               )
               select * from declarations where date_declaration > date_limite
               order by dossier, date_declaration""",
            (delai_mois, etude_id),
        ).fetchall()
    return [DeclarationTardive(**row) for row in rows]


def dossiers_without_piece(etude_id: str, type_piece: str) -> list[DossierPortefeuille]:
    """Les dossiers actifs de l'étude qui n'ont aucune pièce de ce type."""
    if not is_uuid(etude_id) or type_piece not in TYPES_PIECE:
        return []
    return [
        d for d in portfolio_dossiers(etude_id) if d.id not in _dossiers_avec(etude_id, type_piece)
    ]


def _dossiers_avec(etude_id: str, type_piece: str) -> set[str]:
    with connect() as conn:
        rows = conn.execute(
            """select distinct doc.dossier_id::text as id
               from documents doc join dossiers d on d.id = doc.dossier_id
               where d.etude_id = %s and doc.type_piece::text = %s""",
            (etude_id, type_piece),
        ).fetchall()
    return {row["id"] for row in rows}


def has_piece_type(etude_id: str, dossier_id: str, type_piece: str) -> bool:
    """Le dossier de l'étude contient-il une pièce de ce type (par exemple un état du passif) ?"""
    if not (is_uuid(etude_id) and is_uuid(dossier_id)):
        return False
    with connect() as conn:
        row = conn.execute(
            """select exists (
                 select 1 from documents doc join dossiers d on d.id = doc.dossier_id
                 where d.etude_id = %s and doc.dossier_id = %s and doc.type_piece::text = %s)""",
            (etude_id, dossier_id, type_piece),
        ).fetchone()
    return bool(row and row["exists"])


def count_structured(etude_id: str, dossier_ids: list[str]) -> dict[str, int]:
    """Nombre de lignes de chaque table structurée pour ces dossiers de l'étude : un outil sans
    données pour les dossiers consultés n'est pas proposé au LLM."""
    ids = [d for d in dossier_ids if is_uuid(d)]
    if not (is_uuid(etude_id) and ids):
        return {"baux": 0, "prets": 0, "creances": 0}
    with connect() as conn:
        row = conn.execute(
            """select
                 (select count(*) from baux b join dossiers d on d.id = b.dossier_id
                  where d.etude_id = %(e)s and b.dossier_id = any(%(ids)s::uuid[])) as baux,
                 (select count(*) from prets p join dossiers d on d.id = p.dossier_id
                  where d.etude_id = %(e)s and p.dossier_id = any(%(ids)s::uuid[])) as prets,
                 (select count(*) from creances c join dossiers d on d.id = c.dossier_id
                  where d.etude_id = %(e)s and c.dossier_id = any(%(ids)s::uuid[])) as creances""",
            {"e": etude_id, "ids": ids},
        ).fetchone()
    return dict(row)


def read_page(etude_id: str, document_id: str, page: int) -> str | None:
    """Texte d'une page (numérotée à partir de 1), ou None si la pièce n'est pas de l'étude."""
    if not (is_uuid(etude_id) and is_uuid(document_id)):
        return None
    with connect() as conn:
        row = conn.execute(
            """select doc.chemin from documents doc join dossiers d on d.id = doc.dossier_id
               where doc.id = %s and d.etude_id = %s""",
            (document_id, etude_id),
        ).fetchone()
    if row is None:
        return None
    with pymupdf.open(get_settings().corpus_dir / row["chemin"]) as pdf:
        if not 1 <= page <= pdf.page_count:
            return None
        return page_text(pdf[page - 1])


class PieceTrouvee(BaseModel):
    id: str
    dossier_id: str
    nom_fichier: str
    type_piece: str


def find_document(etude_id: str, dossier_ids: list[str], nom_fichier: str) -> PieceTrouvee | None:
    """La pièce de ce nom parmi les dossiers donnés de l'étude (nom exact, sans casse), ou None."""
    ids = [d for d in dossier_ids if is_uuid(d)]
    if not (is_uuid(etude_id) and ids and nom_fichier):
        return None
    with connect() as conn:
        row = conn.execute(
            """select doc.id::text, doc.dossier_id::text, doc.nom_fichier, doc.type_piece::text
               from documents doc join dossiers d on d.id = doc.dossier_id
               where d.etude_id = %s and doc.dossier_id = any(%s::uuid[])
                 and lower(doc.nom_fichier) = lower(%s)
               limit 1""",
            (etude_id, ids, nom_fichier.strip()),
        ).fetchone()
    return PieceTrouvee(**row) if row else None
