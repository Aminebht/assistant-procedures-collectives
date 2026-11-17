"""Fournisseurs d'embeddings : Voyage AI (défaut) ou Gemini.

Le même modèle vectorise les pièces (`make reindex`) et les questions. Le nom du vecteur dense
dans Qdrant porte le fournisseur et le modèle : une question ne peut pas être comparée à des
pièces vectorisées par un autre modèle.

Point d'entrée : `get_embedder()` pour les questions (avec le cache disque de `cache.py`),
`factory.build_embedder()` pour `make reindex`. Le contrat d'un fournisseur est dans `base.py`.
"""

from app.embeddings.base import EmbeddingProvider, InputType
from app.embeddings.factory import get_embedder

__all__ = ["EmbeddingProvider", "InputType", "get_embedder"]
