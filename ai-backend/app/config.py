"""Configuration lue dans l'environnement (le Makefile charge le .env de la racine)."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]

DEFAULT_LLM_MODELS = {"groq": "openai/gpt-oss-120b", "gemini": "gemini-3.5-flash-lite", "stub": ""}
DEFAULT_EMBEDDING_MODELS = {"voyage": "voyage-4-lite", "gemini": "gemini-embedding-2"}


class ConfigurationError(ValueError):
    """Clé absente ou fournisseur inconnu : la route répond 503 avec ce message."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    # LLM : groq (défaut), gemini, ou stub (aucun appel externe, recherche lexicale).
    llm_provider: Literal["groq", "gemini", "stub"] = "groq"
    llm_model: str = ""
    # Embeddings : voyage (défaut) ou gemini. Ignoré en mode stub.
    embedding_provider: Literal["voyage", "gemini"] = "voyage"
    embedding_model: str = ""
    embedding_dim: int = 1024
    # Cache disque des embeddings de questions (app/embeddings/cache.py), relatif à la racine du
    # dépôt ; vide : pas de cache.
    embedding_cache: str = ".cache/embeddings-questions.sqlite"
    # OCR des images des pièces à l'indexation (app/ocr) : aucun (défaut, les pages scannées ne
    # sont pas lues) ou gemini. Modèle vide : celui de Gemini comme LLM. Cache : une image n'est
    # lue qu'une fois.
    ocr_provider: Literal["aucun", "gemini"] = "aucun"
    ocr_model: str = ""
    ocr_cache: str = ".cache/ocr.sqlite"
    # Second LLM qui vérifie chaque affirmation d'une réponse contre les extraits qu'elle cite
    # (app/chat/verificateur.py) : aucun (défaut), gemini ou groq. Modèle vide : celui du
    # fournisseur par défaut. Un autre modèle que le rédacteur est plus indépendant.
    verificateur: Literal["aucun", "gemini", "groq"] = "aucun"
    verificateur_model: str = ""

    groq_api_key: str = ""
    voyage_api_key: str = ""
    gemini_api_key: str = ""

    # Limites du palier gratuit, respectées avant l'appel (un compte payant peut les relever).
    groq_rpm: int = 30
    groq_tpm: int = 8000
    voyage_rpm: int = 3
    voyage_tpm: int = 10000
    # Gemini compte chaque texte d'un lot d'embeddings comme une requête.
    gemini_embed_rpm: int = 100

    # Vides : tirées des ports du .env, comme le fait le Makefile (`make dev`, `make eval`).
    postgres_port: int = 55432
    qdrant_port: int = 16333
    qdrant_url: str = ""
    qdrant_collection: str = "pieces"
    database_url: str = ""
    internal_token: str = "dev-only-internal-token"
    corpus_dir: Path = ROOT / "corpus" / "pdf"
    snapshot_path: Path = ROOT / "corpus" / "qdrant" / "pieces.snapshot"

    top_k: int = 8
    # Choix du dossier pour une question hors dossier (app/chat/routage.py). Vides : les seuils
    # étalonnés pour le modèle d'embedding (SEUILS), aucun filtrage pour un modèle non étalonné.
    routage_plancher: float | None = None
    routage_ecart: float | None = None
    routage_plafond: int = 3
    # Outils métier (données structurées) proposés au LLM qui sait les appeler (Groq) ;
    # false : réponse sans outil, avec les seuls extraits (LLM_TOOLS dans .env).
    llm_tools: bool = True

    @model_validator(mode="after")
    def _default_models(self) -> "Settings":
        self.llm_model = self.llm_model or DEFAULT_LLM_MODELS[self.llm_provider]
        self.embedding_model = (
            self.embedding_model or DEFAULT_EMBEDDING_MODELS[self.embedding_provider]
        )
        self.qdrant_url = self.qdrant_url or f"http://localhost:{self.qdrant_port}"
        self.database_url = (
            self.database_url or f"postgresql://apc:apc@localhost:{self.postgres_port}/apc"
        )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
