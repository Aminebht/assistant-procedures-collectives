import re
from typing import Literal, Protocol

InputType = Literal["document", "query"]


class EmbeddingProvider(Protocol):
    """Ce qu'un fournisseur d'embeddings doit offrir à la recherche et à `make reindex`.

    Pour en ajouter un : une classe avec ces trois attributs et `embed`, un cas dans
    `factory.build_embedder`, un modèle par défaut dans `config.DEFAULT_EMBEDDING_MODELS`, puis
    `make reindex` pour donner aux passages le vecteur de ce modèle (`vector_name`). Les appels
    externes passent par un `RateLimiter` et un réessai (`app/ratelimit.py`) ; une clé absente
    lève `ConfigurationError`.
    """

    name: str  # fournisseur, par exemple « voyage »
    model: str  # modèle, par exemple « voyage-4-lite »
    dim: int  # dimension des vecteurs

    def embed(self, texts: list[str], input_type: InputType) -> list[list[float]]:
        """Vecteurs denses des textes, dans l'ordre."""
        ...


def vector_name(embedder: EmbeddingProvider) -> str:
    """Nom du vecteur dense dans Qdrant, par exemple `dense-voyage-voyage-4-lite`."""
    return "dense-" + re.sub(r"[^a-z0-9.-]+", "-", f"{embedder.name}-{embedder.model}".lower())
