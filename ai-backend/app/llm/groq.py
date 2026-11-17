"""Groq par son API compatible OpenAI (clé gratuite, voir le README)."""

import httpx

from app.config import ConfigurationError
from app.ratelimit import RateLimiter, estimate_tokens, post_with_retry

BASE_URL = "https://api.groq.com/openai/v1"


class GroqProvider:
    name = "groq"

    def __init__(self, api_key: str, model: str, rpm: int, tpm: int) -> None:
        if not api_key:
            raise ConfigurationError(
                "GROQ_API_KEY est vide : renseignez-la dans .env ou passez LLM_PROVIDER=stub"
            )
        self._http = httpx.Client(
            base_url=BASE_URL, headers={"authorization": f"Bearer {api_key}"}, timeout=120
        )
        self._model = model
        self._limiter = RateLimiter(rpm=rpm, tpm=tpm, provider="Groq")

    def complete(self, system: str, prompt: str) -> str:
        body: dict = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            # 0 : la même question donne, autant que le fournisseur le permet, la même réponse.
            "temperature": 0,
        }
        if self._model.startswith("openai/gpt-oss"):
            # Modèle à raisonnement : un effort bas suffit et ménage le quota de jetons.
            body["reasoning_effort"] = "low"
        self._limiter.acquire(estimate_tokens(system + prompt))
        response = post_with_retry(self._http, "/chat/completions", json=body, provider="Groq")
        return response.json()["choices"][0]["message"].get("content") or ""
