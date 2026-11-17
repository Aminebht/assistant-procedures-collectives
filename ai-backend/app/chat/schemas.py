from pydantic import BaseModel, Field


class AnswerRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    etude_id: str = Field(min_length=1)
    # Requis : l'assistant ne cherche que dans le dossier de la conversation.
    dossier_id: str = Field(min_length=1)


class Source(BaseModel):
    document_id: str
    nom_fichier: str
    pages: list[int]


class AnswerResponse(BaseModel):
    answer: str
    confidence: float | None = Field(ge=0, le=1)
    sources: list[Source]
