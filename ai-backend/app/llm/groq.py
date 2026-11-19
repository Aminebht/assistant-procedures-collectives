"""Groq par son API compatible OpenAI (clé gratuite, voir le README)."""

import json
import logging
from collections.abc import Callable

import httpx

from app.config import ConfigurationError
from app.ratelimit import RateLimiter, estimate_tokens, post_with_retry

BASE_URL = "https://api.groq.com/openai/v1"
# Résultat d'outil renvoyé au modèle pendant la boucle, en caractères (quota de jetons).
RESULTAT_MAX = 3000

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

    def boucle_outils(
        self,
        system: str,
        prompt: str,
        tools: list[dict],
        executer: Callable[[str, dict | None], str],
        tours: int,
        *,
        imposer: bool = False,
    ) -> int:
        """Boucle d'appels d'outils : à chaque tour, le modèle demande des outils, `executer`
        les lance, leurs résultats lui reviennent (messages `tool`) ; la boucle s'arrête quand
        il n'en demande plus, ou après `tours` tours. Renvoie le nombre de tours faits.

        Le modèle ne rédige pas ici : ce qu'il demande devient des extraits, et la réponse est
        rédigée ensuite en un seul appel. Un résultat renvoyé au modèle est tronqué
        (`RESULTAT_MAX`) pour tenir dans le quota de jetons ; les extraits, eux, sont complets.
        Un appel que Groq refuse (400) arrête la boucle avec ce qui a déjà été trouvé.
        `imposer` : au premier tour, un outil est obligatoire (`tool_choice="required"`).
        """
        messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
        specs = [{"type": "function", "function": tool} for tool in tools]
        for tour in range(1, tours + 1):
            try:
                message = self._post(
                    messages,
                    tools=specs,
                    tool_choice="required" if imposer and tour == 1 else "auto",
                )
            except httpx.HTTPStatusError as exc:
                if exc.response is None or exc.response.status_code != 400:
                    raise
                log.warning(
                    "appel d'outils refusé par Groq (400) au tour %d : fin de la boucle", tour
                )
                return tour
            appels = message.get("tool_calls") or []
            if not appels:
                return tour
            messages.append(
                {"role": "assistant", "content": message.get("content") or "", "tool_calls": appels}
            )
            for appel in appels:
                fonction = appel.get("function", {})
                try:
                    arguments = json.loads(fonction.get("arguments") or "{}")
                except ValueError:
                    arguments = None
                resultat = executer(
                    fonction.get("name", ""), arguments if isinstance(arguments, dict) else None
                )
                if len(resultat) > RESULTAT_MAX:
                    resultat = resultat[:RESULTAT_MAX] + "\n[… résultat tronqué]"
                messages.append(
                    {"role": "tool", "tool_call_id": appel.get("id", ""), "content": resultat}
                )
        return tours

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
