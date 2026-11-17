"""Collection Qdrant des passages : un vecteur dense par modèle d'embedding (nommé d'après lui)
et un vecteur creux (lexical)."""

from functools import lru_cache

from qdrant_client import QdrantClient, models

from app.config import get_settings

LEXICAL = "lexical"

# Champs filtrables : l'étude et le dossier (cloisonnement), le type de pièce.
INDEXED_FIELDS = ("etude_id", "dossier_id", "document_id", "type_piece")


@lru_cache
def get_client() -> QdrantClient:
    return QdrantClient(url=get_settings().qdrant_url, timeout=60)


def create_collection(client: QdrantClient, name: str, dense: dict[str, int]) -> None:
    """(Re)crée la collection avec un vecteur dense par nom ({nom: dimension}), plus le lexical."""
    if client.collection_exists(name):
        client.delete_collection(name)
    client.create_collection(
        name,
        vectors_config={
            vector: models.VectorParams(size=dim, distance=models.Distance.COSINE)
            for vector, dim in dense.items()
        },
        sparse_vectors_config={LEXICAL: models.SparseVectorParams(modifier=models.Modifier.IDF)},
    )
    for field in INDEXED_FIELDS:
        client.create_payload_index(name, field, models.PayloadSchemaType.KEYWORD)


def dense_vectors(client: QdrantClient, name: str) -> list[str]:
    """Noms des vecteurs denses de la collection."""
    vectors = client.get_collection(name).config.params.vectors
    return sorted(vectors) if isinstance(vectors, dict) else []
