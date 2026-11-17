"""Réponse à une question posée dans un dossier.

Une seule recherche (top-k fixe), une seule génération. L'indice de confiance est la moyenne
des scores de similarité des passages retenus, ramenée entre 0 et 1, et toutes les pièces
retenues sont renvoyées comme sources.
"""

from statistics import fmean

from app.chat.prompt import SYSTEM_PROMPT, build_prompt
from app.chat.schemas import AnswerRequest, AnswerResponse, Source
from app.config import get_settings
from app.embeddings import EmbeddingProvider
from app.llm import LLMProvider
from app.retrieval.search import Hit, search


def answer_question(
    request: AnswerRequest, provider: LLMProvider, embedder: EmbeddingProvider | None
) -> AnswerResponse:
    hits = search(
        request.question,
        etude_id=request.etude_id,
        dossier_id=request.dossier_id,
        embedder=embedder,
        limit=get_settings().top_k,
    )
    answer = provider.complete(SYSTEM_PROMPT, build_prompt(request.question, hits))
    return AnswerResponse(
        answer=answer,
        confidence=confidence(hits, dense=embedder is not None),
        sources=group_sources(hits),
    )


def confidence(hits: list[Hit], *, dense: bool) -> float:
    if not hits:
        return 0.0
    # Score cosinus en mode dense ; score lexical non borné sinon, ramené par s / (1 + s).
    scores = [h.score if dense else h.score / (1 + h.score) for h in hits]
    return round(min(1.0, max(0.0, fmean(scores))), 3)


def group_sources(hits: list[Hit]) -> list[Source]:
    """Une source par pièce, dans l'ordre du meilleur passage, avec ses pages."""
    pages: dict[str, set[int]] = {}
    names: dict[str, str] = {}
    for hit in hits:
        pages.setdefault(hit.document_id, set()).add(hit.page)
        names[hit.document_id] = hit.nom_fichier
    return [
        Source(document_id=doc_id, nom_fichier=names[doc_id], pages=sorted(doc_pages))
        for doc_id, doc_pages in pages.items()
    ]
