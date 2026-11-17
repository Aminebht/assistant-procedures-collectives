"""Limites de débit des paliers gratuits : un pas de côté avant l'appel, une attente sur 429.

Chaque fournisseur a son `RateLimiter` (requêtes et jetons par minute, sur une fenêtre
glissante de 60 s) et passe ses appels HTTP par `post_with_retry`.

Une réponse de l'assistant tourne sous une échéance (`run_within`) : aucune attente, du
limiteur ou d'un réessai, ne la dépasse. Plutôt que d'attendre pour rien, on lève
`QuotaExhausted`, que l'interface affiche comme « quota du fournisseur atteint ».
"""

import re
import threading
import time
from collections import deque
from collections.abc import Callable
from contextvars import ContextVar

import httpx

# Au-delà de cette attente, le quota ne se rétablira pas dans la minute (quota journalier) :
# mieux vaut échouer tout de suite avec un message clair.
MAX_WAIT_S = 90
# Durée accordée à une réponse de l'assistant, attentes comprises. Le backend abandonne
# au bout de AI_TIMEOUT_MS (240 s par défaut) : l'échéance tombe avant, avec de la marge pour
# l'appel en cours, pour que le back reçoive un message clair plutôt qu'un délai dépassé.
REPLY_BUDGET_S = 200

_deadline: ContextVar[float | None] = ContextVar("deadline", default=None)


def run_within[T](seconds: float, fn: Callable[..., T], *args) -> T:
    """Appelle `fn(*args)` sous une échéance de `seconds` (dans le thread courant)."""
    token = _deadline.set(time.monotonic() + seconds)
    try:
        return fn(*args)
    finally:
        _deadline.reset(token)


def passes_deadline(wait: float) -> bool:
    """Attendre `wait` secondes dépasserait-il l'échéance de la réponse en cours ?"""
    deadline = _deadline.get()
    return deadline is not None and time.monotonic() + wait > deadline


def check_wait(provider: str, wait: float, detail: str) -> None:
    """Lève `QuotaExhausted` si attendre `wait` secondes dépasserait l'échéance en cours."""
    if passes_deadline(wait):
        raise QuotaExhausted(quota_message(provider, detail))


class QuotaExhausted(RuntimeError):
    """Quota épuisé (journalier, crédits, ou attente au-delà de l'échéance) : inutile d'attendre."""


def quota_message(provider: str, detail: str) -> str:
    # Le message de Groq nomme l'organisation du compte : inutile de le recopier dans les journaux.
    detail = re.sub(r"org_[A-Za-z0-9]+", "org_…", detail[:300])
    return (
        f"{provider} : quota du fournisseur atteint ({detail}). Voir « Clés et quotas » dans "
        "le README : attendre une minute, changer de modèle (LLM_MODEL), ou LLM_PROVIDER=stub."
    )


class RateLimiter:
    """Attend, avant un appel, que la minute écoulée laisse la place à `tokens` jetons."""

    def __init__(
        self,
        rpm: int,
        tpm: int | None = None,
        provider: str = "limite locale",
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.rpm = rpm
        self.provider = provider
        self.tpm = tpm
        self._calls: deque[tuple[float, int]] = deque()
        self._lock = threading.Lock()
        self._clock = clock
        self._sleep = sleep

    def acquire(self, tokens: int = 0) -> None:
        with self._lock:
            while True:
                now = self._clock()
                while self._calls and now - self._calls[0][0] >= 60:
                    self._calls.popleft()
                used = sum(t for _, t in self._calls)
                fits_tokens = self.tpm is None or not self._calls or used + tokens <= self.tpm
                if len(self._calls) < self.rpm and fits_tokens:
                    self._calls.append((now, tokens))
                    return
                wait = max(0.05, 60 - (now - self._calls[0][0]))
                check_wait(self.provider, wait, f"limite par minute ({self.rpm} requêtes)")
                self._sleep(wait)


def estimate_tokens(text: str) -> int:
    """Majorant grossier pour du français : un jeton pour trois caractères."""
    return len(text) // 3 + 1


def post_with_retry(
    client: httpx.Client,
    url: str,
    *,
    json: dict,
    provider: str,
    attempts: int = 6,
    sleep: Callable[[float], None] = time.sleep,
) -> httpx.Response:
    """POST qui réessaie sur 429 et 5xx, avec l'attente indiquée par `retry-after` ou croissante.

    Lève `QuotaExhausted` quand le fournisseur demande d'attendre plus de `MAX_WAIT_S`, parle
    d'un quota journalier, ou quand l'attente d'un 429 dépasserait l'échéance de la réponse. Sur
    un 5xx, l'échéance arrête aussi les réessais, avec l'erreur du fournisseur.
    """
    for attempt in range(attempts):
        response = client.post(url, json=json)
        if response.status_code != 429 and response.status_code < 500:
            if response.is_error:
                raise httpx.HTTPStatusError(
                    f"{provider} a répondu {response.status_code} : {response.text[:500]}",
                    request=response.request,
                    response=response,
                )
            return response
        # Voyage ne renvoie pas de retry-after : 5, 10, 20, 40 puis 60 s couvrent une minute pleine.
        wait = _retry_after(response) or min(60.0, 5.0 * 2**attempt)
        if response.status_code == 429 and (wait > MAX_WAIT_S or _is_daily(response.text)):
            raise QuotaExhausted(quota_message(provider, response.text))
        if attempt == attempts - 1:
            break
        if response.status_code == 429:
            check_wait(provider, wait, response.text)
        elif passes_deadline(wait):
            break
        sleep(wait)
    raise httpx.HTTPStatusError(
        f"{provider} a répondu {response.status_code} après {attempt + 1} essais : "
        f"{response.text[:300]}",
        request=response.request,
        response=response,
    )


def _retry_after(response: httpx.Response) -> float | None:
    try:
        return float(response.headers["retry-after"])
    except (KeyError, ValueError):
        return None


def _is_daily(body: str) -> bool:
    lowered = body.lower()
    return "per day" in lowered or "perday" in lowered
