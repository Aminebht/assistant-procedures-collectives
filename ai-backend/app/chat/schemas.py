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


class AnswerResponse(BaseModel):
    answer: str
    confidence: float | None = Field(ge=0, le=1)
    sources: list[Source]
