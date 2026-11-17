from functools import lru_cache

from app.config import get_settings
from app.llm.base import LLMProvider
from app.llm.gemini import GeminiProvider
from app.llm.groq import GroqProvider
from app.llm.stub import StubProvider


@lru_cache
def get_provider() -> LLMProvider:
    settings = get_settings()
    if settings.llm_provider == "stub":
        return StubProvider()
    if settings.llm_provider == "gemini":
        return GeminiProvider(api_key=settings.gemini_api_key, model=settings.llm_model)
    return GroqProvider(
        api_key=settings.groq_api_key,
        model=settings.llm_model,
        rpm=settings.groq_rpm,
        tpm=settings.groq_tpm,
    )
