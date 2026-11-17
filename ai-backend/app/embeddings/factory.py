from functools import lru_cache
from pathlib import Path

from app.config import DEFAULT_EMBEDDING_MODELS, ROOT, ConfigurationError, get_settings
from app.embeddings.base import EmbeddingProvider
from app.embeddings.cache import CachedEmbedder
from app.embeddings.gemini import GeminiEmbedder
from app.embeddings.voyage import VoyageProvider


@lru_cache
def get_embedder() -> EmbeddingProvider | None:
    """L'embedder des questions, ou None en mode stub (recherche lexicale, aucun appel).

    Les questions déjà vues sont lues dans le cache disque (`EMBEDDING_CACHE`).
    """
    settings = get_settings()
    if settings.llm_provider == "stub":
        return None
    embedder = build_embedder(settings.embedding_provider)
    if not settings.embedding_cache:
        return embedder
    return CachedEmbedder(embedder, ROOT / Path(settings.embedding_cache).expanduser())


def build_embedder(provider: str) -> EmbeddingProvider:
    """L'embedder d'un fournisseur ; le modèle configuré s'il est le fournisseur choisi."""
    settings = get_settings()
    if provider == settings.embedding_provider:
        model = settings.embedding_model
    elif provider in DEFAULT_EMBEDDING_MODELS:
        model = DEFAULT_EMBEDDING_MODELS[provider]
    else:
        raise ConfigurationError(
            f"fournisseur d'embeddings inconnu : {provider} (voyage ou gemini)"
        )
    if provider == "gemini":
        return GeminiEmbedder(
            api_key=settings.gemini_api_key,
            model=model,
            dim=settings.embedding_dim,
            texts_per_minute=settings.gemini_embed_rpm,
        )
    return VoyageProvider(
        api_key=settings.voyage_api_key,
        model=model,
        dim=settings.embedding_dim,
        rpm=settings.voyage_rpm,
        tpm=settings.voyage_tpm,
    )
