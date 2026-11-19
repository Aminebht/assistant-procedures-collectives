from typing import Literal

from pydantic import BaseModel, Field


class AnswerRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    etude_id: str = Field(min_length=1)
    # None : question sur tout le portefeuille de l'étude. Une chaîne vide reste refusée (422),
    # pour ne pas confondre « aucun dossier » avec un identifiant mal transmis.
    dossier_id: str | None = Field(default=None, min_length=1)


class Source(BaseModel):
    document_id: str
    nom_fichier: str
    pages: list[int]


class Affirmation(BaseModel):
    """Une affirmation de la réponse, jugée par le vérificateur contre les extraits cités."""

    texte: str
    # Numéros des renvois [n] de la réponse, c'est-à-dire des sources affichées.
    renvois: list[int]
    verdict: Literal["confirmee", "contredite", "non_trouvee"]
    explication: str = ""


class Verification(BaseModel):
    """Le détail de l'indice quand le vérificateur (`VERIFICATEUR`) a jugé la réponse."""

    affirmations: list[Affirmation]
    appuyees: int
    total: int
    modele: str


class AnswerResponse(BaseModel):
    answer: str
    confidence: float | None = Field(ge=0, le=1)
    sources: list[Source]
    # None : vérificateur désactivé, en panne, ou rien à vérifier (abstention, sans citation).
    verification: Verification | None = None
