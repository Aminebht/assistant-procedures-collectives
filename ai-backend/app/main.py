"""Point d'entrée FastAPI du ai-backend."""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.chat.routes import router as chat_router
from app.config import ConfigurationError, get_settings
from app.ratelimit import QuotaExhausted
from app.retrieval.search import IndexMismatch

# Les journaux de l'application (une ligne par réponse, voir app/chat/routes.py) à côté de
# ceux d'uvicorn.
logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s %(message)s")
log = logging.getLogger(__name__)

app = FastAPI(title="ai-backend")
app.include_router(chat_router)


@app.exception_handler(QuotaExhausted)
async def quota_exhausted(request: Request, exc: Exception) -> JSONResponse:
    """Quota du fournisseur atteint : 429, que le backend traduit pour l'interface."""
    log.warning("quota atteint route=%s", request.url.path)
    return JSONResponse(status_code=429, content={"detail": str(exc), "code": "quota"})


@app.exception_handler(ConfigurationError)
@app.exception_handler(IndexMismatch)
async def service_unavailable(request: Request, exc: Exception) -> JSONResponse:
    """Clé absente, base à réindexer : un message lisible côté backend."""
    code = "index" if isinstance(exc, IndexMismatch) else "configuration"
    log.warning("service indisponible route=%s code=%s", request.url.path, code)
    return JSONResponse(status_code=503, content={"detail": str(exc), "code": code})


@app.get("/health")
def health() -> dict[str, str]:
    settings = get_settings()
    stub = settings.llm_provider == "stub"
    return {
        "status": "ok",
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
        "embeddings": "lexical"
        if stub
        else f"{settings.embedding_provider}:{settings.embedding_model}",
    }
