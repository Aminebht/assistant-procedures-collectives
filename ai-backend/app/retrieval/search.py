"""Recherche des passages d'un dossier."""

from dataclasses import dataclass

from qdrant_client import models

from app.config import get_settings
from app.embeddings import EmbeddingProvider
from app.embeddings.base import vector_name
from app.retrieval.lexical import sparse_vector
from app.retrieval.store import LEXICAL, dense_vectors, get_client


@dataclass(frozen=True)
class Hit:
    score: float
    document_id: str
    nom_fichier: str
    type_piece: str
    page: int
    text: str


class IndexMismatch(RuntimeError):
    """La base n'a pas été vectorisée avec le modèle d'embedding configuré."""


def scope_filter(etude_id: str, dossier_id: str | None) -> models.Filter:
    """Filtre de cloisonnement : toujours l'étude, et le dossier quand il est connu."""
    conditions = [models.FieldCondition(key="etude_id", match=models.MatchValue(value=etude_id))]
    if dossier_id:
        conditions.append(
            models.FieldCondition(key="dossier_id", match=models.MatchValue(value=dossier_id))
        )
    return models.Filter(must=conditions)


def search(
    query: str,
    *,
    etude_id: str,
    dossier_id: str | None,
    embedder: EmbeddingProvider | None,
    limit: int,
) -> list[Hit]:
    """Recherche dense avec l'embedder configuré, lexicale sans embedder (mode stub)."""
    settings = get_settings()
    client = get_client()
    if embedder is not None:
        using = vector_name(embedder)
        available = dense_vectors(client, settings.qdrant_collection)
        if using not in available:
            raise IndexMismatch(
                f"la base vectorielle contient {available or 'aucun vecteur dense'}, "
                f"pas « {using} » (EMBEDDING_PROVIDER, EMBEDDING_MODEL) : lancez make reindex"
            )
        [query_vector] = embedder.embed([query], input_type="query")
    else:
        indices, values = sparse_vector(query)
        using, query_vector = LEXICAL, models.SparseVector(indices=indices, values=values)

    response = client.query_points(
        settings.qdrant_collection,
        query=query_vector,
        using=using,
        query_filter=scope_filter(etude_id, dossier_id),
        limit=limit,
        with_payload=True,
    )
    return [
        Hit(
            score=point.score,
            document_id=point.payload["document_id"],
            nom_fichier=point.payload["nom_fichier"],
            type_piece=point.payload["type_piece"],
            page=point.payload["page"],
            text=point.payload["text"],
        )
        for point in response.points
        if point.payload
    ]
