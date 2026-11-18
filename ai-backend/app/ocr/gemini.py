"""OCR par Gemini (Google AI Studio) : le modèle lit l'image et la retranscrit.

Sur le palier gratuit, Google peut se servir des contenus envoyés : bien pour un corpus fictif,
pas pour de vraies pièces (palier payant sans réutilisation, ou OCR local).
"""

from google import genai
from google.genai import types

from app.config import ConfigurationError
from app.llm.gemini import with_retry
from app.ocr.base import CONSIGNE


class GeminiOcr:
    name = "gemini"

    def __init__(self, api_key: str, model: str) -> None:
        if not api_key:
            raise ConfigurationError(
                "GEMINI_API_KEY est vide : renseignez-la dans .env ou mettez OCR_PROVIDER=aucun"
            )
        self._client = genai.Client(api_key=api_key)
        self.model = model

    def lire(self, png: bytes) -> str:
        response = with_retry(
            lambda: self._client.models.generate_content(
                model=self.model,
                contents=[types.Part.from_bytes(data=png, mime_type="image/png"), CONSIGNE],
                config=types.GenerateContentConfig(temperature=0),
            )
        )
        return response.text or ""
