"""Réponse à une question, posée dans un dossier ou sur tout le portefeuille de l'étude.

Dans un dossier : une recherche (top-k fixe) dans ce dossier, une génération.
Hors dossier : le choix du ou des dossiers se fait sans LLM (`app/chat/routage.py`), puis la
même recherche, avec le même vecteur de question, dans les dossiers retenus (budget de passages
partagé entre eux). Aucun dossier pertinent : réponse d'abstention fixe, sans appel au LLM.

Outils métier (`app/tools/metier.py`) : le code ne propose que ceux qui ont des données pour les
dossiers consultés ; le LLM choisit lesquels appeler, dans un appel court, d'après la question
seule ; le code les exécute, étude imposée, et leurs résultats deviennent des extraits numérotés
à la suite des passages ; le LLM rédige ensuite une seule fois, avec tous les extraits.

Sources : les pièces que la réponse cite (`app/chat/citations.py`). L'indice (champ
`confidence`) est la part des montants et dates de la réponse retrouvés dans les extraits cités
(`app/chat/verification.py`) ; None quand il n'y a rien à vérifier, et pour une abstention, qui
n'a pas non plus de sources.
"""

import logging

from app.chat import citations, routage, verification
from app.chat.prompt import (
    CONSIGNE_OUTILS,
    SYSTEM_PROMPT,
    build_prompt,
    format_extraits,
    question_outils,
)
from app.chat.schemas import AnswerRequest, AnswerResponse, Source
from app.config import get_settings
from app.embeddings import EmbeddingProvider
from app.llm import LLMProvider
from app.llm.base import ToolCallingProvider
from app.retrieval.search import (
    Hit,
    QueryVector,
    best_score_by_dossier,
    query_vector,
    search_vector,
    termes_absents,
)
from app.tools import metier
from app.tools.data import count_structured, get_dossier, list_dossiers
from app.tools.registry import TOOLS

log = logging.getLogger(__name__)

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
    fiches = {d.id: d for d in dossiers}
    query = query_vector(request.question, embedder)

    if request.dossier_id:
        retenus = [request.dossier_id]
        if request.dossier_id not in noms and (
            dossier := get_dossier(request.etude_id, request.dossier_id)
        ):
            noms[dossier.id] = dossier.nom  # dossier archivé : absent de list_dossiers
            fiches[dossier.id] = dossier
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
    # Preuve mot à mot, sans LLM : les mots de la question absents des dossiers consultés
    # (« pimkie »). Le LLM juge seulement s'ils désignent une société absente.
    perimetre = dossiers_cherches[0] if len(dossiers_cherches) == 1 else dossiers_cherches
    absents = termes_absents(request.question, etude_id=request.etude_id, dossiers=perimetre)
    # Outils : le LLM choisit d'après la question seule, le code les exécute, leurs résultats
    # s'ajoutent aux extraits. Le stub et Gemini ne choisissent pas : ni menu ni requête.
    if settings.llm_tools and isinstance(provider, ToolCallingProvider):
        outils = menu_outils(request.etude_id, dossiers_cherches, noms)
        if outils:
            executer = Executeur(request.etude_id, dossiers_cherches, noms, hits, outils)
            demande = question_outils(request.question, [noms[d] for d in dossiers_cherches])
            for nom, arguments in provider.choose_tools(CONSIGNE_OUTILS, demande, outils):
                executer(nom, arguments)
            # Noms des outils seulement : ni la question ni les données dans les journaux.
            log.info("outils proposés=%d appelés=%s", len(outils), executer.appels or "-")
    consultes = [fiches[d] for d in dossiers_cherches if d in fiches]
    prompt = build_prompt(request.question, hits, noms, absents, consultes)
    answer = provider.complete(SYSTEM_PROMPT, prompt)
    cited = citations.citer(answer, hits)
    if cited.sources:
        # Seules les pièces citées sont des sources ; les renvois [n] remplacent « Extrait n ».
        return AnswerResponse(
            answer=cited.texte,
            confidence=verification.indice(cited.texte, [h.text for h in cited.extraits]),
            sources=cited.sources,
        )
    if citations.cite_fiche(answer):
        # Réponse tirée de la fiche du dossier (plateforme) : pas de pièce à citer ni à vérifier.
        return AnswerResponse(answer=answer, confidence=None, sources=[])
    if citations.est_abstention(answer):
        return AnswerResponse(answer=answer, confidence=None, sources=[])
    # Réponse sans citation (consigne mal suivie) : toutes les pièces lues, plutôt qu'aucune.
    return AnswerResponse(
        answer=answer,
        confidence=verification.indice(answer, [h.text for h in hits]),
        sources=group_sources(hits),
    )


def menu_outils(etude_id: str, dossiers: list[str], noms: dict[str, str]) -> list[dict]:
    """Les outils qui ont des données pour les dossiers consultés, avec le choix du dossier
    restreint à ces dossiers (par leur nom)."""
    lignes = count_structured(etude_id, dossiers)
    choix = [noms[d] for d in dossiers if d in noms]
    if not choix:
        return []
    menu = []
    for nom, table in metier.TABLES.items():
        if lignes.get(table, 0) == 0:
            continue
        outil = TOOLS[nom]
        parametres = {**outil.parameters, "properties": {"dossier": {
            **outil.parameters["properties"]["dossier"], "enum": choix}}}  # fmt: skip
        menu.append({"name": nom, "description": outil.description, "parameters": parametres})
    return menu


class Executeur:
    """Lance les outils que le LLM demande : étude imposée, dossier ramené à son identifiant
    parmi les dossiers consultés, résultats ajoutés aux extraits (`hits`) à la suite. Ne lève
    jamais : une demande impossible renvoie un message au LLM."""

    def __init__(
        self,
        etude_id: str,
        dossiers: list[str],
        noms: dict[str, str],
        hits: list[Hit],
        outils: list[dict],
    ) -> None:
        self._etude_id = etude_id
        self._ids = {noms[d]: d for d in dossiers if d in noms}
        self._noms = noms
        self._hits = hits
        self._proposes = {o["name"] for o in outils}
        self._deja: dict[tuple[str, str], str] = {}
        self.appels: list[str] = []

    def __call__(self, nom: str, arguments: dict | None) -> str:
        if nom not in self._proposes:
            return f"Erreur : l'outil « {nom} » n'est pas disponible."
        dossier = (arguments or {}).get("dossier")
        if dossier not in self._ids:
            return f"Erreur : dossier inconnu. Dossiers possibles : {', '.join(self._ids)}."
        cle = (nom, dossier)
        if cle in self._deja:
            return self._deja[cle]
        self.appels.append(nom)
        extraits = TOOLS[nom].run(self._etude_id, self._ids[dossier])
        if not extraits:
            resultat = "Aucune donnée structurée pour ce dossier."
        else:
            debut = len(self._hits) + 1
            self._hits.extend(extraits)
            resultat = format_extraits(extraits, self._noms, debut)
        self._deja[cle] = resultat
        return resultat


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


def group_sources(hits: list[Hit]) -> list[Source]:
    """Une source par pièce, dans l'ordre du meilleur passage, avec ses pages."""
    pages: dict[str, set[int]] = {}
    names: dict[str, str] = {}
    for hit in hits:
        if not hit.document_id:
            continue  # données de la plateforme : pas une pièce
        pages.setdefault(hit.document_id, set()).add(hit.page)
        names[hit.document_id] = hit.nom_fichier
    return [
        Source(document_id=doc_id, nom_fichier=names[doc_id], pages=sorted(doc_pages))
        for doc_id, doc_pages in pages.items()
    ]
