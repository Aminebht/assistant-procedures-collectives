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

import json
import logging
import time
from dataclasses import dataclass
from decimal import Decimal

import httpx

from app.chat import citations, routage, verification
from app.chat import verificateur as verificateur_mod
from app.chat.prompt import (
    CONSIGNE_BOUCLE,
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
from app.ratelimit import QuotaExhausted
from app.retrieval.search import (
    Hit,
    QueryVector,
    best_score_by_dossier,
    query_vector,
    search_vector,
    termes_absents,
)
from app.tools import agent, metier
from app.tools.data import Dossier, count_structured, get_dossier, list_dossiers
from app.tools.registry import TOOLS

log = logging.getLogger(__name__)

# Tours de la boucle d'appels d'outils : assez pour enchaîner deux ou trois étapes, borné par
# l'échéance d'une réponse (200 s) et le quota de jetons du palier gratuit.
TOURS_OUTILS = 4

# Reconnue comme abstention par l'éval (« ne trouve pas ») ; la question hors dossier n'a trouvé
# aucun dossier assez proche dans l'étude.
ABSTENTION_PORTEFEUILLE = (
    "Je ne trouve pas cette information dans les dossiers de votre portefeuille. "
    "Précisez le dossier concerné."
)


@dataclass
class Recherche:
    """Ce que la recherche, sans LLM, donne à la suite : dossiers cherchés et passages."""

    noms: dict[str, str]
    fiches: dict[str, Dossier]
    portefeuille: bool
    dossiers_cherches: list[str]
    hits: list[Hit]


def rechercher(
    etude_id: str, dossier_id: str | None, question: str, embedder: EmbeddingProvider | None
) -> Recherche:
    """Choix des dossiers (page du dossier, dossier nommé ou vote) et passages envoyés au LLM.

    Partagé par la réponse et par la mesure du rappel de la recherche (`eval/rappel.py`).
    """
    settings = get_settings()
    dossiers = list_dossiers(etude_id)
    noms = {d.id: d.nom for d in dossiers}
    fiches = {d.id: d for d in dossiers}
    query = query_vector(question, embedder)

    # Portée « portefeuille » possible seulement sans dossier ouvert ni nommé : une question
    # posée dans un dossier garde le pipeline du dossier.
    portefeuille = False
    if dossier_id:
        retenus = [dossier_id]
        if dossier_id not in noms and (dossier := get_dossier(etude_id, dossier_id)):
            noms[dossier.id] = dossier.nom  # dossier archivé : absent de list_dossiers
            fiches[dossier.id] = dossier
        partager = False
    elif nommes := routage.dossiers_nommes(question, dossiers):
        retenus, partager = nommes, True
    else:
        portefeuille = True
        scores = best_score_by_dossier(
            query, etude_id=etude_id, dossiers=list(noms), limit=settings.routage_plafond
        )
        retenus = routage.choisir(
            scores, routage.seuils(query.using, settings), settings.routage_plafond
        )
        # Sans seuils étalonnés, garder plusieurs dossiers ne signale pas une vraie égalité :
        # une seule recherche sur l'ensemble, plutôt qu'un budget partagé à l'aveugle.
        partager = routage.est_etalonne(query.using)

    dossiers_cherches = retenus[: settings.routage_plafond]
    hits = (
        passages(query, etude_id, dossiers_cherches, settings.top_k, partager=partager)
        if dossiers_cherches
        else []
    )
    return Recherche(noms, fiches, portefeuille, dossiers_cherches, hits)


def answer_question(
    request: AnswerRequest,
    provider: LLMProvider,
    embedder: EmbeddingProvider | None,
    verificateur: tuple[LLMProvider, str] | None = None,
) -> AnswerResponse:
    settings = get_settings()
    recherche = rechercher(request.etude_id, request.dossier_id, request.question, embedder)
    noms, fiches = recherche.noms, recherche.fiches
    portefeuille, dossiers_cherches = recherche.portefeuille, recherche.dossiers_cherches
    hits = recherche.hits

    avec_outils = settings.llm_tools and isinstance(provider, ToolCallingProvider)
    if not dossiers_cherches and not (portefeuille and avec_outils):
        return AnswerResponse(answer=ABSTENTION_PORTEFEUILLE, confidence=None, sources=[])
    # Preuve mot à mot, sans LLM : les mots de la question absents des pièces (« pimkie ») ;
    # sur tout le portefeuille quand la question y porte, sinon sur les dossiers consultés.
    if portefeuille:
        perimetre: str | list[str] = list(noms)
    else:
        perimetre = dossiers_cherches[0] if len(dossiers_cherches) == 1 else dossiers_cherches
    absents = termes_absents(request.question, etude_id=request.etude_id, dossiers=perimetre)

    # Analyse de la portée, dans un appel court sur la question seule : le LLM choisit les
    # outils ; un outil de portefeuille choisi fait de la question une question de portefeuille.
    # Le stub et Gemini ne choisissent pas : ni menu ni requête.
    extraits_portefeuille: list[Hit] = []
    if avec_outils:
        outils = menu_outils(request.etude_id, dossiers_cherches, noms) if dossiers_cherches else []
        if portefeuille:
            outils += menu_portefeuille()
        # Outils de la boucle : sur les dossiers retenus, ou sur toute l'étude (portefeuille).
        ouverts = list(noms) if portefeuille else dossiers_cherches
        boucle = hasattr(provider, "boucle_outils")
        if boucle:
            outils += agent.menu([noms[d] for d in ouverts])
        if outils:
            contexte = agent.Contexte(request.etude_id, {noms[d]: d for d in ouverts}, embedder)
            executer = Executeur(
                request.etude_id, dossiers_cherches, noms, hits, outils,
                contexte=contexte, portefeuille=portefeuille,
            )  # fmt: skip
            demande = question_outils(
                request.question, [noms[d] for d in dossiers_cherches], portefeuille=portefeuille
            )
            tours = 1
            try:
                if boucle:
                    # Plusieurs tours : le LLM voit le résultat d'un outil avant le suivant.
                    # Hors dossier, la question porte sur le portefeuille : sans outil, la
                    # réponse ne verrait que les passages de trois dossiers au plus. Le premier
                    # tour impose donc un appel (mesuré : sinon gpt-oss-20b s'arrête d'emblée).
                    tours = provider.boucle_outils(  # type: ignore[attr-defined]
                        CONSIGNE_BOUCLE, demande, outils, executer, TOURS_OUTILS,
                        imposer=portefeuille,
                    )  # fmt: skip
                else:
                    for nom, arguments in provider.choose_tools(CONSIGNE_OUTILS, demande, outils):
                        executer(nom, arguments)
            except (QuotaExhausted, httpx.HTTPError) as exc:
                # Les outils sont un plus : en panne (quota, fournisseur), on continue avec ce
                # qui a été trouvé ; une question sans dossier pertinent s'abstient sans LLM.
                log.warning("appel d'outils interrompu : %s", type(exc).__name__)
            log.info(
                "outils proposés=%d tours=%d appelés=%s",
                len(outils), tours, executer.appels or "-",
            )  # fmt: skip
            extraits_portefeuille = executer.extraits_portefeuille

    if extraits_portefeuille:
        # Portée « portefeuille » : les données de tous les dossiers, sans passages de quelques
        # dossiers qui orienteraient la réponse vers eux.
        hits = list(extraits_portefeuille)
        consultes = []
    elif not dossiers_cherches:
        # Ni dossier assez proche ni outil de portefeuille qui réponde : abstention fixe.
        return AnswerResponse(answer=ABSTENTION_PORTEFEUILLE, confidence=None, sources=[])
    else:
        # Repli, ou question sur un ou quelques dossiers : le pipeline des dossiers retenus.
        consultes = [fiches[d] for d in dossiers_cherches if d in fiches]
    prompt = build_prompt(request.question, hits, noms, absents, consultes)
    answer = provider.complete(SYSTEM_PROMPT, prompt)
    cited = citations.citer(answer, hits)
    if not cited.sources and cited.extraits:
        # Seules des données de la plateforme sont citées : pas de pièce à montrer ni à vérifier.
        return AnswerResponse(answer=cited.texte, confidence=None, sources=[])
    if cited.sources:
        # Seules les pièces citées sont des sources ; les renvois [n] remplacent « Extrait n ».
        confidence = verification.indice(cited.texte, [h.text for h in cited.extraits])
        verifiee = None
        if verificateur is not None:
            # Second LLM (VERIFICATEUR) : l'indice devient la part des affirmations confirmées ;
            # en panne, la réponse garde l'indice des chiffres.
            renvois = {s.document_id: n for n, s in enumerate(cited.sources, start=1)}
            verifiee = verificateur_mod.verifier(
                *verificateur, cited.texte, cited.extraits, renvois
            )
            if verifiee is not None:
                confidence = round(verifiee.appuyees / verifiee.total, 3)
        return AnswerResponse(
            answer=cited.texte, confidence=confidence, sources=cited.sources, verification=verifiee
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


def menu_portefeuille() -> list[dict]:
    """Les outils de portefeuille : ils portent sur toute l'étude, sans choix de dossier."""
    return [
        {"name": nom, "description": TOOLS[nom].description, "parameters": schema}
        for nom, schema in metier.PORTEFEUILLE.items()
    ]


def filtres(nom: str, arguments: dict) -> dict | str:
    """Les filtres d'un outil de portefeuille, vérifiés d'après son schéma ; un message
    d'erreur (str) si un filtre est invalide ou un filtre requis manque."""
    schema = metier.PORTEFEUILLE[nom]
    retenus: dict = {}
    for cle, regle in schema.get("properties", {}).items():
        valeur = arguments.get(cle)
        if valeur in (None, ""):
            continue
        types = regle.get("type")
        types = types if isinstance(types, list) else [types]
        if "enum" in regle:
            valeurs = [v for v in regle["enum"] if v is not None]
            if valeur not in valeurs:
                return f"Erreur : « {cle} » doit valoir l'une de : {', '.join(valeurs)}."
            retenus[cle] = valeur
        elif "number" in types:
            if not isinstance(valeur, int | float) or isinstance(valeur, bool):
                return f"Erreur : « {cle} » doit être un nombre."
            retenus[cle] = Decimal(str(valeur))
        else:
            retenus[cle] = str(valeur).strip()[:100]
    manquants = [cle for cle in schema.get("required", []) if cle not in retenus]
    if manquants:
        return f"Erreur : paramètre requis manquant : {', '.join(manquants)}."
    return retenus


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
        *,
        contexte: agent.Contexte | None = None,
        portefeuille: bool = False,
    ) -> None:
        self._contexte = contexte
        self._hors_dossier = portefeuille
        self._etude_id = etude_id
        self._ids = {noms[d]: d for d in dossiers if d in noms}
        self._noms = noms
        self._hits = hits
        self._proposes = {o["name"] for o in outils}
        self._deja: dict[tuple, str] = {}
        self.appels: list[str] = []
        self.extraits_portefeuille: list[Hit] = []

    def __call__(self, nom: str, arguments: dict | None) -> str:
        """Lance l'outil et trace l'appel : outil, arguments, durée (jamais la question)."""
        debut = time.perf_counter()
        resultat = self._lancer(nom, arguments)
        log.info(
            "outil=%s arguments=%s duree_ms=%d resultat=%s",
            nom,
            json.dumps(arguments or {}, ensure_ascii=False, default=str)[:300],
            (time.perf_counter() - debut) * 1000,
            "erreur" if resultat.startswith("Erreur") else "ok",
        )
        return resultat

    def _lancer(self, nom: str, arguments: dict | None) -> str:
        if nom not in self._proposes:
            return f"Erreur : l'outil « {nom} » n'est pas disponible."
        if nom in agent.OUTILS and self._contexte is not None:
            return self._agent(nom, arguments or {})
        if nom in metier.PORTEFEUILLE:
            return self._portefeuille(nom, arguments or {})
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

    def _agent(self, nom: str, arguments: dict) -> str:
        """Un outil de la boucle (`app/tools/agent.py`) : étude et dossiers imposés."""
        assert self._contexte is not None
        cle = (nom, json.dumps(arguments, sort_keys=True, default=str))
        if cle in self._deja:
            return self._deja[cle]
        self.appels.append(nom)
        extraits = agent.executer(self._contexte, nom, arguments)
        if isinstance(extraits, str):
            resultat = extraits
        elif not extraits:
            resultat = "Aucun résultat."
        else:
            debut = len(self._hits) + 1
            self._hits.extend(extraits)
            if self._hors_dossier:
                # Hors dossier, la réponse se fonde sur ce que les outils ont trouvé.
                self.extraits_portefeuille.extend(extraits)
            resultat = format_extraits(extraits, self._noms, debut)
        self._deja[cle] = resultat
        return resultat

    def _portefeuille(self, nom: str, arguments: dict) -> str:
        """Un outil de portefeuille : toute l'étude, filtres vérifiés, étude imposée."""
        choisis = filtres(nom, arguments)
        if isinstance(choisis, str):
            return choisis
        cle = (nom, tuple(sorted(choisis.items())))
        if cle in self._deja:
            return self._deja[cle]
        self.appels.append(nom)
        extraits = TOOLS[nom].run(self._etude_id, **choisis)
        if not extraits:
            resultat = "Aucune donnée du portefeuille ne correspond."
        else:
            debut = len(self._hits) + 1
            self._hits.extend(extraits)
            self.extraits_portefeuille.extend(extraits)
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
