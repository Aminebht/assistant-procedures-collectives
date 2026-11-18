"""Choix du ou des dossiers d'une question posée hors dossier, sans LLM.

1. Un dossier nommé dans la question (nom, débiteur ou enseigne) est retenu d'office.
2. Sinon, chaque dossier est noté par son meilleur passage (requête groupée Qdrant), puis :
   - plancher : un dossier sous ce score n'est pas retenu ; aucun au-dessus, l'assistant
     s'abstient sans appeler le LLM ;
   - écart : on garde les dossiers dont la note est proche de la meilleure (ambiguïté réelle,
     par exemple une créance URSSAF déclarée dans deux dossiers) ;
   - plafond : au plus ce nombre de dossiers.

Les seuils dépendent du modèle d'embedding (l'échelle des scores en dépend) : ils sont étalonnés
par nom de vecteur. Un modèle non étalonné (Gemini, lexical du mode stub) ne filtre rien.
"""

import math
import re
import unicodedata
from dataclasses import dataclass

from app.config import Settings
from app.tools.data import Dossier


@dataclass(frozen=True)
class Seuils:
    plancher: float
    ecart: float


# Étalonné le 18/11/2026 sur les questions de eval/preparation.yaml et eval/pieges.yaml posées
# hors dossier, remesuré après la réindexation (contexte « pièce › section » en tête des passages) :
# - plancher : bonnes réponses ≥ 0,454 ; question sans dossier (Orpea vu de l'étude A) 0,347.
#   B8 (0,390) passe dessous à raison : l'information n'existe pas, l'abstention est attendue.
# - écart entre le 1er et le 2e dossier : ≥ 0,042 quand un seul dossier est attendu (0,104 avant
#   la réindexation), 0,012 pour B7, le seul exemple où deux dossiers sont attendus. Gardé à 0,07 :
#   garder un dossier de trop partage les passages, en perdre un coupe la réponse en deux.
SEUILS = {"dense-voyage-voyage-4-lite": Seuils(plancher=0.40, ecart=0.07)}
SANS_FILTRE = Seuils(plancher=0.0, ecart=math.inf)

# Formes juridiques et mots qui ne désignent pas à eux seuls un dossier.
_FORMES = frozenset("sa sas sasu sarl sci snc eurl se enseigne".split())


def est_etalonne(using: str) -> bool:
    return using in SEUILS


def seuils(using: str, settings: Settings) -> Seuils:
    defaut = SEUILS.get(using, SANS_FILTRE)
    return Seuils(
        plancher=defaut.plancher
        if settings.routage_plancher is None
        else settings.routage_plancher,
        ecart=defaut.ecart if settings.routage_ecart is None else settings.routage_ecart,
    )


def normalise(texte: str) -> str:
    """Minuscules, sans accents ni ponctuation, mots séparés par une espace."""
    texte = unicodedata.normalize("NFKD", texte.lower())
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", texte))


def appellations(dossier: Dossier) -> set[str]:
    """Les noms sous lesquels un AJ peut citer le dossier : « ACIAM (enseigne Camaïeu) » donne
    « aciam » et « camaieu », en plus du nom du dossier."""
    morceaux = [dossier.nom, *re.split(r"[()]", dossier.debiteur)]
    noms = set()
    for morceau in morceaux:
        mots = [m for m in normalise(morceau).split() if m not in _FORMES]
        nom = " ".join(mots)
        if len(nom) >= 3:
            noms.add(nom)
    return noms


def dossiers_nommes(question: str, dossiers: list[Dossier]) -> list[str]:
    """Identifiants des dossiers cités par leur nom, en mots entiers, dans l'ordre de la liste."""
    texte = f" {normalise(question)} "
    return [d.id for d in dossiers if any(f" {nom} " in texte for nom in appellations(d))]


def choisir(scores: dict[str, float], seuils: Seuils, plafond: int) -> list[str]:
    """Dossiers retenus d'après leur note, du meilleur au moins bon ; vide : aucun pertinent."""
    classes = sorted(
        ((score, dossier) for dossier, score in scores.items() if score > 0), reverse=True
    )
    if not classes or classes[0][0] < seuils.plancher:
        return []
    meilleur = classes[0][0]
    retenus = [
        dossier
        for score, dossier in classes
        if score >= seuils.plancher and meilleur - score <= seuils.ecart
    ]
    return retenus[:plafond]
