"""Snapshot Qdrant livré avec le dépôt : `make dev` le restaure si la collection manque.

uv run python -m app.retrieval.snapshot restore   # restaure si absente
uv run python -m app.retrieval.snapshot save      # écrit corpus/qdrant/pieces.snapshot
"""

import sys

import httpx

from app.config import get_settings
from app.retrieval.store import get_client


def save_snapshot() -> None:
    settings = get_settings()
    client = get_client()
    description = client.create_snapshot(settings.qdrant_collection, wait=True)
    if description is None:
        raise RuntimeError("Qdrant n'a pas créé de snapshot")
    collection_url = f"{settings.qdrant_url}/collections/{settings.qdrant_collection}"
    url = f"{collection_url}/snapshots/{description.name}"
    settings.snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    out_path = settings.snapshot_path
    with httpx.stream("GET", url, timeout=120) as response, out_path.open("wb") as out:
        response.raise_for_status()
        for block in response.iter_bytes():
            out.write(block)
    client.delete_snapshot(settings.qdrant_collection, description.name, wait=True)
    print(f"snapshot écrit : {settings.snapshot_path}")


def restore_snapshot(force: bool = False) -> None:
    settings = get_settings()
    if not force and get_client().collection_exists(settings.qdrant_collection):
        print(f"collection « {settings.qdrant_collection} » déjà présente")
        return
    if not settings.snapshot_path.exists():
        raise SystemExit(f"snapshot absent : {settings.snapshot_path} (lancez make reindex)")
    url = f"{settings.qdrant_url}/collections/{settings.qdrant_collection}/snapshots/upload"
    with settings.snapshot_path.open("rb") as snapshot:
        response = httpx.post(
            url,
            params={"priority": "snapshot", "wait": "true"},
            files={"snapshot": (settings.snapshot_path.name, snapshot)},
            timeout=300,
        )
    response.raise_for_status()
    print(f"collection « {settings.qdrant_collection} » restaurée depuis le snapshot")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "restore"
    if command == "save":
        save_snapshot()
    elif command == "restore":
        restore_snapshot(force="--force" in sys.argv)
    else:
        raise SystemExit(f"commande inconnue : {command}")
