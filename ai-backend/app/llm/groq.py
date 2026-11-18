"""Groq par son API compatible OpenAI (clé gratuite, voir le README)."""

import json
import logging

import httpx

from app.config import ConfigurationError
from app.ratelimit import RateLimiter, estimate_tokens, post_with_retry

BASE_URL = "https://api.groq.com/openai/v1"

log = logging.getLogger(__name__)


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
        messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
        return self._post(messages).get("content") or ""

    def choose_tools(
        self, system: str, prompt: str, tools: list[dict]
    ) -> list[tuple[str, dict | None]]:
        """Les outils que le modèle choisit d'appeler, sans les lancer : (nom, arguments).

        Format observé chez Groq (gpt-oss) : un appel d'outil arrive sans `content`, avec
        `tool_calls[].function.arguments` en chaîne JSON ; des arguments illisibles donnent None.
        Un appel mal formé que Groq refuse (400) vaut « aucun outil » plutôt qu'une erreur.
        """
        messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
        specs = [{"type": "function", "function": tool} for tool in tools]
        try:
            message = self._post(messages, tools=specs, tool_choice="auto")
        except httpx.HTTPStatusError as exc:
            if exc.response is None or exc.response.status_code != 400:
                raise
            log.warning("choix d'outils refusé par Groq (400) : réponse sans outil")
            return []
        choix = []
        for appel in message.get("tool_calls") or []:
            fonction = appel.get("function", {})
            try:
                arguments = json.loads(fonction.get("arguments") or "{}")
            except ValueError:
                arguments = None
            choix.append(
                (fonction.get("name", ""), arguments if isinstance(arguments, dict) else None)
            )
        return choix

    def _post(self, messages: list[dict], **options) -> dict:
        body: dict = {
            "model": self._model,
            "messages": messages,
            # 0 : la même question donne, autant que le fournisseur le permet, la même réponse.
            "temperature": 0,
            **options,
        }
        if self._model.startswith("openai/gpt-oss"):
            # Modèle à raisonnement : un effort bas suffit et ménage le quota de jetons.
            body["reasoning_effort"] = "low"
        # Toute la conversation compte, résultats d'outils compris, pas seulement la question.
        self._limiter.acquire(estimate_tokens(json.dumps(messages, ensure_ascii=False)))
        response = post_with_retry(self._http, "/chat/completions", json=body, provider="Groq")
        return response.json()["choices"][0]["message"]
