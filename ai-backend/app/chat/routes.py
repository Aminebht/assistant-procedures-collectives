import logging
import time
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.concurrency import run_in_threadpool

from app.chat.schemas import AnswerRequest, AnswerResponse
from app.chat.service import answer_question
from app.chat.verificateurs import get_verificateur
from app.config import get_settings
from app.embeddings import EmbeddingProvider, get_embedder
from app.llm import LLMProvider, get_provider
from app.ratelimit import REPLY_BUDGET_S, run_within


def require_internal_token(x_internal_token: Annotated[str, Header()] = "") -> None:
    """Seul le backend appelle ce service ; il présente un jeton partagé."""
    if x_internal_token != get_settings().internal_token:
        raise HTTPException(status_code=401, detail="jeton interne invalide")


log = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/assistant", dependencies=[Depends(require_internal_token)])


@router.post("/reply")
async def reply(
    request: AnswerRequest,
    provider: Annotated[LLMProvider, Depends(get_provider)],
    embedder: Annotated[EmbeddingProvider | None, Depends(get_embedder)],
    verificateur: Annotated[tuple[LLMProvider, str] | None, Depends(get_verificateur)],
) -> AnswerResponse:
    # Les attentes des quotas tiennent dans l'échéance ; au-delà, 429 « quota atteint ».
    debut = time.monotonic()
    response = await run_in_threadpool(
        run_within, REPLY_BUDGET_S, answer_question, request, provider, embedder, verificateur
    )
    # Identifiants et mesures seulement : ni la question ni la réponse dans les journaux.
    log.info(
        "réponse etude=%s dossier=%s sources=%d confiance=%s verifiees=%s duree_s=%.1f",
        request.etude_id,
        request.dossier_id,
        len(response.sources),
        response.confidence,
        f"{v.appuyees}/{v.total}" if (v := response.verification) else "-",
        time.monotonic() - debut,
    )
    return response
