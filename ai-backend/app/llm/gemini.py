"""Gemini par l'API Google AI Studio (repli facultatif ; palier gratuit très limité)."""

import time
from collections.abc import Callable
from typing import Any

from google import genai
from google.genai import errors, types

from app.config import ConfigurationError
from app.ratelimit import QuotaExhausted, check_wait, passes_deadline, quota_message


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model: str) -> None:
        if not api_key:
            raise ConfigurationError(
                "GEMINI_API_KEY est vide : renseignez-la dans .env ou changez de fournisseur"
            )
        self._client = genai.Client(api_key=api_key)
        self._model = model

    def complete(self, system: str, prompt: str) -> str:
        response = with_retry(
            lambda: self._client.models.generate_content(
                model=self._model,
                contents=prompt,
                config=types.GenerateContentConfig(system_instruction=system, temperature=0),
            )
        )
        return response.text or ""


def with_retry[T](
    call: Callable[[], T], attempts: int = 5, sleep: Callable[[float], Any] = time.sleep
) -> T:
    """Réessaie sur 429 et 503 (quotas par minute, surcharge), avec une attente croissante.

    Un quota journalier épuisé ne se rétablit pas en quelques minutes : on échoue tout de suite,
    comme quand l'attente dépasserait l'échéance de la réponse (`app.ratelimit.run_within`).
    Sur 503, l'échéance arrête aussi les réessais, avec l'erreur de Gemini.
    Gemini comme LLM n'a pas de `RateLimiter` : son palier gratuit n'a pas de limite par minute
    mesurée ici (README, « Gemini comme LLM ») ; ses 429 passent par cette attente.
    """
    for attempt in range(attempts):
        try:
            return call()
        except errors.APIError as exc:
            if exc.code not in (429, 503):
                raise
            if exc.code == 429 and ("PerDay" in str(exc) or attempt == attempts - 1):
                raise QuotaExhausted(quota_message("Gemini", str(exc))) from exc
            if attempt == attempts - 1:
                raise
            wait = min(60, 5 * 2**attempt)
            if exc.code == 429:
                check_wait("Gemini", wait, str(exc))
            elif passes_deadline(wait):
                raise
            sleep(wait)
    raise AssertionError("inaccessible")
