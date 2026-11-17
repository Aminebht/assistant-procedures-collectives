"""Cache disque des embeddings de questions.

Une question déjà vectorisée par le même modèle ne coûte plus d'appel : rejouer `make eval`
ne revectorise rien, ce qui compte avec Voyage sans carte (3 requêtes par minute). Seules les
questions passent par le cache ; les pièces sont dans le snapshot.

Le cache est une base SQLite (`EMBEDDING_CACHE`, `.cache/embeddings-questions.sqlite` par
défaut, ignoré par git), partagée entre `make dev` et `make eval`. La clé porte le fournisseur,
le modèle, la dimension et le texte exact : changer de modèle ne relit jamais un ancien vecteur.
"""

import hashlib
import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.embeddings.base import EmbeddingProvider, InputType


class CachedEmbedder:
    """Enveloppe un `EmbeddingProvider` : les questions déjà vues sont lues sur disque."""

    def __init__(self, inner: EmbeddingProvider, path: Path) -> None:
        self.inner = inner
        self.name = inner.name
        self.model = inner.model
        self.dim = inner.dim
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("create table if not exists vecteurs (cle text primary key, vecteur text)")

    def embed(self, texts: list[str], input_type: InputType) -> list[list[float]]:
        if input_type != "query":
            return self.inner.embed(texts, input_type)
        keys = [self._key(t) for t in texts]
        found = self._read(keys)
        missing = [i for i, k in enumerate(keys) if k not in found]
        if missing:
            vectors = self.inner.embed([texts[i] for i in missing], input_type)
            self._write([(keys[i], v) for i, v in zip(missing, vectors, strict=True)])
            found.update((keys[i], v) for i, v in zip(missing, vectors, strict=True))
        return [found[k] for k in keys]

    def _key(self, text: str) -> str:
        raw = "\0".join([self.name, self.model, str(self.dim), text])
        return hashlib.sha256(raw.encode()).hexdigest()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        # Une connexion par appel, validée puis fermée : FastAPI sert sur plusieurs threads.
        db = sqlite3.connect(self._path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def _read(self, keys: list[str]) -> dict[str, list[float]]:
        with self._connect() as db:
            rows = db.execute(
                f"select cle, vecteur from vecteurs where cle in ({','.join('?' * len(keys))})",
                keys,
            ).fetchall()
        return {key: json.loads(vector) for key, vector in rows}

    def _write(self, items: list[tuple[str, list[float]]]) -> None:
        with self._connect() as db:
            db.executemany(
                "insert or replace into vecteurs values (?, ?)",
                [(key, json.dumps(vector)) for key, vector in items],
            )
