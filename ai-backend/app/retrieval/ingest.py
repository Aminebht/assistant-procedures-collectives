"""Indexation du corpus dans Qdrant (`make reindex`).

Lit la liste des pièces dans Postgres, découpe chaque PDF par page, calcule les vecteurs et
réécrit la collection. Chaque passage porte un vecteur dense par modèle d'embedding, nommé
d'après lui (`dense-voyage-voyage-4-lite`, `dense-gemini-gemini-embedding-2`), et un vecteur
lexical.

Les vecteurs denses déjà présents dans la collection sont repris tels quels quand le texte des
passages n'a pas changé : réindexer avec une seule clé ne perd pas les vecteurs de l'autre
fournisseur. Par défaut, seul le fournisseur du .env est calculé, et seulement si ses vecteurs
ne peuvent pas être repris (aucun en mode stub). `--embeddings` force le calcul des fournisseurs
nommés.

    uv run python -m app.retrieval.ingest [--snapshot] [--embeddings voyage,gemini]
"""

import argparse
import uuid
from dataclasses import dataclass

from qdrant_client import QdrantClient, models

from app.config import get_settings
from app.db import connect
from app.embeddings.base import vector_name
from app.embeddings.factory import build_embedder
from app.ocr import get_ocr
from app.retrieval.chunking import Passage, pdf_passages
from app.retrieval.lexical import sparse_vector
from app.retrieval.snapshot import save_snapshot
from app.retrieval.store import LEXICAL, create_collection, dense_vectors, get_client

_DOCUMENTS = """
    select doc.id::text as document_id, doc.dossier_id::text as dossier_id,
           d.etude_id::text as etude_id, doc.nom_fichier, doc.chemin, doc.type_piece::text
    from documents doc join dossiers d on d.id = doc.dossier_id
    order by doc.chemin
"""


@dataclass(frozen=True)
class Record:
    id: str
    document: dict
    index: int
    passage: Passage


def load_records() -> list[Record]:
    settings = get_settings()
    with connect() as conn:
        documents = conn.execute(_DOCUMENTS).fetchall()
    records = []
    ocr = get_ocr()  # OCR_PROVIDER : les pages scannées ne sont lues qu'avec un OCR
    for doc in documents:
        chemin = str(settings.corpus_dir / doc["chemin"])
        for index, passage in enumerate(pdf_passages(chemin, ocr)):
            point_id = uuid.uuid5(uuid.NAMESPACE_URL, f"{doc['document_id']}:{index}")
            records.append(Record(str(point_id), doc, index, passage))
    print(f"{len(documents)} pièces, {len(records)} passages")
    return records


def reusable_vectors(
    client: QdrantClient, collection: str, records: list[Record]
) -> dict[str, list[list[float]]]:
    """Vecteurs denses de la collection actuelle, par nom, si aucun passage n'a changé."""
    if not client.collection_exists(collection):
        return {}
    names = dense_vectors(client, collection)
    if not names:
        return {}
    old: dict[str, tuple[str, dict]] = {}
    offset = None
    while True:
        points, offset = client.scroll(
            collection, limit=256, offset=offset, with_payload=["text"], with_vectors=names
        )
        for point in points:
            old[str(point.id)] = ((point.payload or {}).get("text", ""), point.vector or {})
        if offset is None:
            break
    reused = {}
    for name in names:
        same = all(
            r.id in old and old[r.id][0] == r.passage.text and name in old[r.id][1] for r in records
        )
        if same:
            reused[name] = [old[r.id][1][name] for r in records]
        else:
            print(f"vecteurs « {name} » abandonnés : le corpus a changé depuis leur calcul")
    return reused


def build_points(
    records: list[Record], dense: dict[str, list[list[float]]]
) -> list[models.PointStruct]:
    points = []
    for position, record in enumerate(records):
        indices, values = sparse_vector(record.passage.text)
        vectors: dict = {LEXICAL: models.SparseVector(indices=indices, values=values)}
        for name, vecs in dense.items():
            vectors[name] = vecs[position]
        doc = record.document
        points.append(
            models.PointStruct(
                id=record.id,
                vector=vectors,
                payload={
                    "etude_id": doc["etude_id"],
                    "dossier_id": doc["dossier_id"],
                    "document_id": doc["document_id"],
                    "nom_fichier": doc["nom_fichier"],
                    "type_piece": doc["type_piece"],
                    "page": record.passage.page,
                    "chunk_index": record.index,
                    "text": record.passage.text,
                },
            )
        )
    return points


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--snapshot", action="store_true", help="écrit aussi le snapshot du corpus")
    parser.add_argument(
        "--embeddings", help="fournisseurs à recalculer, séparés par des virgules (voyage,gemini)"
    )
    args = parser.parse_args()

    settings = get_settings()
    client = get_client()
    records = load_records()
    dense = reusable_vectors(client, settings.qdrant_collection, records)

    if args.embeddings is not None:
        embedders = [build_embedder(p) for p in args.embeddings.split(",") if p]
    elif settings.llm_provider == "stub":
        embedders = []
    else:
        embedders = [build_embedder(settings.embedding_provider)]
        if vector_name(embedders[0]) in dense:
            embedders = []
    computed = {vector_name(e) for e in embedders}
    for name in sorted(set(dense) - computed):
        print(f"vecteurs « {name} » repris de la collection actuelle")
    for embedder in embedders:
        name = vector_name(embedder)
        print(f"vectorisation par {embedder.name} ({embedder.model}) → « {name} »")
        vectors = embedder.embed([r.passage.text for r in records], input_type="document")
        if len(vectors) != len(records):
            raise RuntimeError(f"{len(vectors)} vecteurs reçus pour {len(records)} passages")
        dense[name] = vectors

    if args.snapshot and not dense:
        # Le snapshot livré doit contenir des vecteurs denses.
        raise SystemExit("aucun vecteur dense (mode stub ?) : snapshot non écrit (voir .env)")
    create_collection(
        client, settings.qdrant_collection, {name: len(v[0]) for name, v in dense.items()}
    )
    client.upload_points(
        settings.qdrant_collection, build_points(records, dense), batch_size=128, wait=True
    )
    print(
        f"{len(records)} passages indexés dans « {settings.qdrant_collection} », "
        f"vecteurs denses : {sorted(dense) or 'aucun'}"
    )
    if args.snapshot:
        save_snapshot()


if __name__ == "__main__":
    main()
