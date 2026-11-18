"""Recherche des passages, cloisonnée à l'étude et, au besoin, à un ou plusieurs dossiers.

La question est vectorisée une fois (`query_vector`) ; le même vecteur sert à noter les dossiers
(`best_score_by_dossier`) puis à chercher les passages (`search_vector`).
"""

from dataclasses import dataclass

from qdrant_client import models

from app.config import get_settings
from app.embeddings import EmbeddingProvider
from app.embeddings.base import vector_name
from app.retrieval.lexical import sparse_vector, tokenize
from app.retrieval.store import LEXICAL, dense_vectors, get_client


@dataclass(frozen=True)
class Hit:
    score: float
    document_id: str
    nom_fichier: str
    type_piece: str
    page: int
    text: str
    dossier_id: str = ""
    # Autres pièces dont l'extrait est tiré, (document_id, nom_fichier) : le total d'un outil
    # métier vient de plusieurs pièces.
    autres_pieces: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class QueryVector:
    """Le vecteur de la question et le nom du vecteur Qdrant auquel il se compare."""

    using: str
    vector: list[float] | models.SparseVector


class IndexMismatch(RuntimeError):
    """La base n'a pas été vectorisée avec le modèle d'embedding configuré."""


def scope_filter(etude_id: str, dossiers: str | list[str] | None) -> models.Filter:
    """Filtre de cloisonnement : toujours l'étude, et le ou les dossiers quand ils sont connus."""
    conditions = [models.FieldCondition(key="etude_id", match=models.MatchValue(value=etude_id))]
    if isinstance(dossiers, str) and dossiers:
        match = models.MatchValue(value=dossiers)
        conditions.append(models.FieldCondition(key="dossier_id", match=match))
    elif isinstance(dossiers, list):
        # Une liste vide ne doit rien trouver, pas élargir la recherche à toute l'étude.
        conditions.append(
            models.FieldCondition(key="dossier_id", match=models.MatchAny(any=dossiers))
        )
    return models.Filter(must=conditions)


def query_vector(query: str, embedder: EmbeddingProvider | None) -> QueryVector:
    """Vecteur dense avec l'embedder configuré, lexical sans embedder (mode stub)."""
    if embedder is None:
        indices, values = sparse_vector(query)
        return QueryVector(LEXICAL, models.SparseVector(indices=indices, values=values))
    using = vector_name(embedder)
    available = dense_vectors(get_client(), get_settings().qdrant_collection)
    if using not in available:
        raise IndexMismatch(
            f"la base vectorielle contient {available or 'aucun vecteur dense'}, "
            f"pas « {using} » (EMBEDDING_PROVIDER, EMBEDDING_MODEL) : lancez make reindex"
        )
    [vector] = embedder.embed([query], input_type="query")
    return QueryVector(using, vector)


def search_vector(
    query: QueryVector, *, etude_id: str, dossiers: str | list[str] | None, limit: int
) -> list[Hit]:
    """Les `limit` passages les plus proches dans le périmètre donné."""
    response = get_client().query_points(
        get_settings().qdrant_collection,
        query=query.vector,
        using=query.using,
        query_filter=scope_filter(etude_id, dossiers),
        limit=limit,
        with_payload=True,
    )
    return [_hit(point.score, point.payload) for point in response.points if point.payload]


@dataclass(frozen=True)
class PassageIndexe:
    """Un passage tel qu'il est rangé dans l'index, avec sa position dans la pièce."""

    document_id: str
    dossier_id: str
    nom_fichier: str
    position: int
    page: int
    text: str


def passages_indexes(*, etude_id: str, dossiers: list[str]) -> list[PassageIndexe]:
    """Tous les passages des dossiers donnés, par pièce et dans l'ordre (mesure du rappel)."""
    client, collection = get_client(), get_settings().qdrant_collection
    filtre = scope_filter(etude_id, dossiers)
    resultat: list[PassageIndexe] = []
    offset = None
    while True:
        points, offset = client.scroll(
            collection, scroll_filter=filtre, limit=256, offset=offset, with_payload=True
        )
        resultat += [
            PassageIndexe(
                document_id=p.payload["document_id"],
                dossier_id=p.payload.get("dossier_id", ""),
                nom_fichier=p.payload["nom_fichier"],
                position=p.payload["chunk_index"],
                page=p.payload["page"],
                text=p.payload["text"],
            )
            for p in points
            if p.payload
        ]
        if offset is None:
            return sorted(resultat, key=lambda p: (p.document_id, p.position))


def best_score_by_dossier(
    query: QueryVector, *, etude_id: str, dossiers: list[str], limit: int
) -> dict[str, float]:
    """Note des `limit` meilleurs dossiers : le score de leur meilleur passage. Une seule requête
    groupée, de coût indépendant du nombre de dossiers de l'étude."""
    if not dossiers:
        return {}
    response = get_client().query_points_groups(
        get_settings().qdrant_collection,
        group_by="dossier_id",
        query=query.vector,
        using=query.using,
        query_filter=scope_filter(etude_id, dossiers),
        limit=limit,
        group_size=1,
        with_payload=False,
    )
    return {str(group.id): group.hits[0].score for group in response.groups if group.hits}


def termes_absents(question: str, *, etude_id: str, dossiers: str | list[str]) -> list[str]:
    """Mots de la question qui n'apparaissent dans aucune pièce des dossiers donnés.

    Index lexical (sans casse ni accents, sans dépendre du modèle d'embedding), une requête
    par mot, envoyées en un seul aller-retour. Les mots outils et les nombres sont ignorés.
    """
    mots = list(dict.fromkeys(m for m in tokenize(question) if m.isalpha() and len(m) >= 3))
    if not mots:
        return []
    requetes = []
    for mot in mots:
        indices, values = sparse_vector(mot)
        requetes.append(
            models.QueryRequest(
                query=models.SparseVector(indices=indices, values=values),
                using=LEXICAL,
                filter=scope_filter(etude_id, dossiers),
                limit=1,
            )
        )
    reponses = get_client().query_batch_points(get_settings().qdrant_collection, requetes)
    return [
        mot
        for mot, reponse in zip(mots, reponses, strict=True)
        if not any(point.score > 0 for point in reponse.points)
    ]


def _hit(score: float, payload: dict) -> Hit:
    return Hit(
        score=score,
        document_id=payload["document_id"],
        nom_fichier=payload["nom_fichier"],
        type_piece=payload["type_piece"],
        page=payload["page"],
        text=payload["text"],
        dossier_id=payload.get("dossier_id", ""),
    )
