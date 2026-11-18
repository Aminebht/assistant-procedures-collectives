from typing import Protocol, runtime_checkable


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


@runtime_checkable
class ToolCallingProvider(Protocol):
    """Capacité facultative : choisir des outils (`app/tools/metier.py`) d'après la question.

    Le choix se fait à part, sans les extraits : devant des extraits qui semblent suffire, le
    modèle répond seul et n'appelle pas l'outil (mesuré sur gpt-oss-20b). Un fournisseur sans
    cette capacité (stub, Gemini ici) répond avec les seuls extraits : l'assistant perd les
    données structurées, il ne casse pas. `tools` : nom, description et schéma JSON des
    paramètres ; renvoie (nom, arguments), arguments à None s'ils sont illisibles.
    """

    def choose_tools(
        self, system: str, prompt: str, tools: list[dict]
    ) -> list[tuple[str, dict | None]]: ...
