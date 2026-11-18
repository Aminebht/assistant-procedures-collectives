from functools import lru_cache
from pathlib import Path

from app.config import DEFAULT_LLM_MODELS, ROOT, get_settings
from app.ocr.base import OcrProvider
from app.ocr.cache import CachedOcr
from app.ocr.gemini import GeminiOcr


@lru_cache
def get_ocr() -> OcrProvider | None:
    """L'OCR des images des pièces (`OCR_PROVIDER`), ou None : les images ne sont pas lues."""
    settings = get_settings()
    if settings.ocr_provider == "aucun":
        return None
    ocr = GeminiOcr(
        api_key=settings.gemini_api_key,
        model=settings.ocr_model or DEFAULT_LLM_MODELS["gemini"],
    )
    if not settings.ocr_cache:
        return ocr
    return CachedOcr(ocr, ROOT / Path(settings.ocr_cache).expanduser())
