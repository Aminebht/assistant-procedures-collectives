"""Réponse à une question, posée dans un dossier ou sur tout le portefeuille de l'étude.

Dans un dossier : une recherche (top-k fixe) dans ce dossier, une génération.
Hors dossier : le choix du ou des dossiers se fait sans LLM (`app/chat/routage.py`), puis la
même recherche, avec le même vecteur de question, dans les dossiers retenus (budget de passages
partagé entre eux). Aucun dossier pertinent : réponse d'abstention fixe, sans appel au LLM.

Sources : les pièces que la réponse cite (`app/chat/citations.py`). Une abstention n'a ni
sources ni indice de confiance. L'indice de confiance est la moyenne des scores de similarité
des passages retenus, ramenée entre 0 et 1.
"""

from statistics import fmean

from app.chat import citations, routage
from app.chat.prompt import SYSTEM_PROMPT, build_prompt
from app.chat.schemas import AnswerRequest, AnswerResponse, Source
from app.config import get_settings
from app.embeddings import EmbeddingProvider
from app.llm import LLMProvider
from app.retrieval.search import (
    Hit,
    QueryVector,
    best_score_by_dossier,
    query_vector,
    search_vector,
)
from app.tools.data import get_dossier, list_dossiers

# Reconnue comme abstention par l'éval (« ne trouve pas ») ; la question hors dossier n'a trouvé
# aucun dossier assez proche dans l'étude.
ABSTENTION_PORTEFEUILLE = (
    "Je ne trouve pas cette information dans les dossiers de votre portefeuille. "
    "Précisez le dossier concerné."
)


def answer_question(
    request: AnswerRequest, provider: LLMProvider, embedder: EmbeddingProvider | None
) -> AnswerResponse:
    settings = get_settings()
    dossiers = list_dossiers(request.etude_id)
    noms = {d.id: d.nom for d in dossiers}
    query = query_vector(request.question, embedder)

    if request.dossier_id:
        retenus = [request.dossier_id]
        if request.dossier_id not in noms and (
            dossier := get_dossier(request.etude_id, request.dossier_id)
        ):
            noms[dossier.id] = dossier.nom  # dossier archivé : absent de list_dossiers
        partager = False
    elif nommes := routage.dossiers_nommes(request.question, dossiers):
        retenus, partager = nommes, True
    else:
        scores = best_score_by_dossier(
            query,
            etude_id=request.etude_id,
            dossiers=list(noms),
            limit=settings.routage_plafond,
        )
        retenus = routage.choisir(
            scores, routage.seuils(query.using, settings), settings.routage_plafond
        )
        if not retenus:
            return AnswerResponse(answer=ABSTENTION_PORTEFEUILLE, confidence=None, sources=[])
        # Sans seuils étalonnés, garder plusieurs dossiers ne signale pas une vraie égalité :
        # une seule recherche sur l'ensemble, plutôt qu'un budget partagé à l'aveugle.
        partager = routage.est_etalonne(query.using)

    dossiers_cherches = retenus[: settings.routage_plafond]
    hits = passages(query, request.etude_id, dossiers_cherches, settings.top_k, partager=partager)
    answer = provider.complete(SYSTEM_PROMPT, build_prompt(request.question, hits, noms))
    cited = citations.citer(answer, hits)
    if cited.sources:
        # Seules les pièces citées sont des sources ; les renvois [n] remplacent « Extrait n ».
        return AnswerResponse(
            answer=cited.texte,
            confidence=confidence(hits, dense=embedder is not None),
            sources=cited.sources,
        )
    if citations.est_abstention(answer):
        return AnswerResponse(answer=answer, confidence=None, sources=[])
    # Réponse sans citation (consigne mal suivie) : toutes les pièces lues, plutôt qu'aucune.
    return AnswerResponse(
        answer=answer,
        confidence=confidence(hits, dense=embedder is not None),
        sources=group_sources(hits),
    )


def passages(
    query: QueryVector, etude_id: str, dossiers: list[str], top_k: int, *, partager: bool
) -> list[Hit]:
    """Les passages des dossiers retenus. Budget partagé quand la question les concerne tous
    (égalité réelle, dossiers nommés) : une recherche commune pourrait être accaparée par un
    seul d'entre eux."""
    if len(dossiers) == 1:
        return search_vector(query, etude_id=etude_id, dossiers=dossiers[0], limit=top_k)
    if not partager:
        return search_vector(query, etude_id=etude_id, dossiers=dossiers, limit=top_k)
    hits = [
        hit
        for dossier, part in zip(dossiers, repartir(top_k, len(dossiers)), strict=True)
        for hit in search_vector(query, etude_id=etude_id, dossiers=dossier, limit=part)
    ]
    return sorted(hits, key=lambda h: h.score, reverse=True)


def repartir(total: int, parts: int) -> list[int]:
    """`total` en `parts` entiers presque égaux, le reste aux premiers : 8 en 3 donne 3, 3, 2."""
    base, reste = divmod(total, parts)
    return [base + (i < reste) for i in range(parts)]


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
