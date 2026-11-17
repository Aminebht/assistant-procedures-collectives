"""Embeddings Gemini (repli facultatif)."""

from google import genai
from google.genai import types

from app.config import ConfigurationError
from app.embeddings.base import InputType
from app.llm.gemini import with_retry
from app.ratelimit import RateLimiter

# L'API accepte au plus 100 textes par appel d'embedding. Le palier gratuit compte chaque texte
# d'un lot comme une requête (quota mesuré le 02/11 : 100 par minute).
_EMBED_BATCH = 100
_TASKS = {"document": "RETRIEVAL_DOCUMENT", "query": "RETRIEVAL_QUERY"}


class GeminiEmbedder:
    name = "gemini"

    def __init__(self, api_key: str, model: str, dim: int, texts_per_minute: int = 100) -> None:
        if not api_key:
            raise ConfigurationError(
                "GEMINI_API_KEY est vide : renseignez-la dans .env "
                "ou passez EMBEDDING_PROVIDER=voyage"
            )
        self._client = genai.Client(api_key=api_key)
        self.model = model
        self.dim = dim
        # Le limiteur compte les textes, pas les appels : un « jeton » vaut ici un texte.
        self._limiter = RateLimiter(rpm=texts_per_minute, tpm=texts_per_minute, provider="Gemini")
        self._batch = min(_EMBED_BATCH, texts_per_minute)

    def embed(self, texts: list[str], input_type: InputType) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self._batch):
            batch = texts[start : start + self._batch]
            self._limiter.acquire(len(batch))
            response = with_retry(
                lambda batch=batch: self._client.models.embed_content(
                    model=self.model,
                    contents=batch,
                    config=types.EmbedContentConfig(
                        task_type=_TASKS[input_type], output_dimensionality=self.dim
                    ),
                )
            )
            vectors.extend(list(e.values or []) for e in response.embeddings or [])
        return vectors
