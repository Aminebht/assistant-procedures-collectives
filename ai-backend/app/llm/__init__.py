"""Fournisseurs de LLM : Groq (défaut), Gemini, ou un bouchon sans clé.

Point d'entrée : `get_provider()`, choisi par `LLM_PROVIDER` et `LLM_MODEL`. Le contrat d'un
fournisseur est dans `base.py`.
"""

from app.llm.base import LLMProvider
from app.llm.factory import get_provider

__all__ = ["LLMProvider", "get_provider"]
