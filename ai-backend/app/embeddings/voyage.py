"""Voyage AI (clé gratuite, voir le README)."""

from collections.abc import Iterator

import httpx

from app.config import ConfigurationError
from app.embeddings.base import InputType
from app.ratelimit import RateLimiter, estimate_tokens, post_with_retry

BASE_URL = "https://api.voyageai.com/v1"
# Au plus 1 000 textes par appel (limite de l'API).
_MAX_BATCH = 1000


class VoyageProvider:
    name = "voyage"

    def __init__(self, api_key: str, model: str, dim: int, rpm: int, tpm: int) -> None:
        if not api_key:
            raise ConfigurationError(
                "VOYAGE_API_KEY est vide : renseignez-la dans .env ou passez LLM_PROVIDER=stub"
            )
        self._http = httpx.Client(
            base_url=BASE_URL, headers={"authorization": f"Bearer {api_key}"}, timeout=120
        )
        self.model = model
        self.dim = dim
        self._limiter = RateLimiter(rpm=rpm, tpm=tpm, provider="Voyage")
        # Un lot ne dépasse jamais le quota de jetons d'une minute.
        self._batch_tokens = max(1, tpm * 9 // 10)

    def embed(self, texts: list[str], input_type: InputType) -> list[list[float]]:
        vectors: list[list[float]] = []
        for batch in self._batches(texts):
            self._limiter.acquire(sum(estimate_tokens(t) for t in batch))
            response = post_with_retry(
                self._http,
                "/embeddings",
                json={
                    "input": batch,
                    "model": self.model,
                    "input_type": input_type,
                    "output_dimension": self.dim,
                },
                provider="Voyage",
            )
            data = sorted(response.json()["data"], key=lambda item: item["index"])
            vectors.extend(item["embedding"] for item in data)
        return vectors

    def _batches(self, texts: list[str]) -> Iterator[list[str]]:
        batch: list[str] = []
        tokens = 0
        for text in texts:
            cost = estimate_tokens(text)
            if batch and (tokens + cost > self._batch_tokens or len(batch) == _MAX_BATCH):
                yield batch
                batch, tokens = [], 0
            batch.append(text)
            tokens += cost
        if batch:
            yield batch
