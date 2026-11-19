from functools import lru_cache

from app.config import DEFAULT_LLM_MODELS, get_settings
from app.llm import LLMProvider
from app.llm.gemini import GeminiProvider
from app.llm.groq import GroqProvider


@lru_cache
def get_verificateur() -> tuple[LLMProvider, str] | None:
    """Le LLM vérificateur et son modèle (`VERIFICATEUR`), ou None : pas de vérification.

    Une clé absente lève `ConfigurationError` (503), comme pour le rédacteur : une
    configuration fausse se voit tout de suite plutôt que d'être ignorée.
    """
    settings = get_settings()
    if settings.verificateur == "aucun":
        return None
    modele = settings.verificateur_model or DEFAULT_LLM_MODELS[settings.verificateur]
    if settings.verificateur == "gemini":
        return GeminiProvider(api_key=settings.gemini_api_key, model=modele), modele
    # Groq : son propre limiteur, en plus de celui du rédacteur ; le quota par minute est commun.
    provider = GroqProvider(
        api_key=settings.groq_api_key, model=modele, rpm=settings.groq_rpm, tpm=settings.groq_tpm
    )
    return provider, modele
