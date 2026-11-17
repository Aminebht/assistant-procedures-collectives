"""Accès aux données de la plateforme (dossiers, créances, pages des pièces), toujours cloisonné
à une étude.

Les identifiants viennent de l'appelant : un identifiant qui n'est pas un UUID ne trouve rien
(None ou liste vide), au lieu de faire échouer la requête Postgres.
"""

import uuid
from datetime import date
from decimal import Decimal

import pymupdf
from pydantic import BaseModel

from app.config import get_settings
from app.db import connect
from app.retrieval.chunking import TEXT_FLAGS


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
                      c.document_id::text
               from creances c join dossiers d on d.id = c.dossier_id
               where d.etude_id = %s and c.dossier_id = %s
               order by c.date_declaration, c.creancier""",
            (etude_id, dossier_id),
        ).fetchall()
    return [Creance(**row) for row in rows]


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
        return pdf[page - 1].get_text("text", sort=True, flags=TEXT_FLAGS)
