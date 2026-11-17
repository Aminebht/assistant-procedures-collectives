from typing import Protocol


class LLMProvider(Protocol):
    """Ce que la réponse (`app/chat/service.py`) attend d'un LLM : un texte pour une invite.

    Pour en ajouter un : une classe avec `name` et `complete`, un cas dans
    `factory.get_provider`, une valeur de `LLM_PROVIDER` et un modèle par défaut dans
    `config.DEFAULT_LLM_MODELS`. Les appels externes passent par `app/ratelimit.py` pour tenir
    les quotas et l'échéance d'une réponse : un `RateLimiter` quand la limite par minute est
    connue, et `post_with_retry` (HTTP) ou `with_retry` (SDK Gemini) pour les réessais. Une clé
    absente lève `ConfigurationError` (503). `groq.py` (API compatible OpenAI), `gemini.py`
    (SDK, sans `RateLimiter`) et `stub.py` (sans appel) en sont trois exemples.
    """

    name: str  # fournisseur, par exemple « groq »

    def complete(self, system: str, prompt: str) -> str:
        """Renvoie la réponse du modèle à `prompt`, sous la consigne `system`."""
        ...
