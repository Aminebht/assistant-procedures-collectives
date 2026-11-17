"""Notation d'une réponse de l'assistant : fonctions pures, testées dans test_scoring.py."""

import re
import unicodedata
from dataclasses import dataclass, field

# Formulations d'abstention reconnues (après normalisation : minuscules, sans accents).
_ABSTENTION = re.compile(
    r"ne trouve pas|n'ai pas trouve|pas trouve|aucune information|pas d'information|"
    r"ne dispose pas|ne permet(tent)? pas|pas en mesure|ne figure pas|ne contient pas|"
    r"aucun element|impossible de repondre|je ne sais pas|n'est pas mentionne|pas disponible"
)


_TIRETS = str.maketrans({c: "-" for c in "‐‑‒–—−"})
_MOIS = {
    m: i + 1
    for i, m in enumerate(
        "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre "
        "decembre".split()
    )
}
_DATE_EN_LETTRES = re.compile(r"\b(\d{1,2})(?:er)? (" + "|".join(_MOIS) + r") (\d{4})\b")
_DATE_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_DATE_POINTS = re.compile(r"\b(\d{1,2})[.-](\d{1,2})[.-](\d{4})\b")
# Un montant à la française : milliers séparés par une espace ou un point, décimales après une
# virgule (« 186 000,00 », « 186.000 », « 1 380 749,55 »).
_MONTANT = re.compile(r"(?<![\d.,])\d{1,3}(?:[ .]\d{3})+(?:,\d+)?(?![\d])|(?<![\d.,])\d+,\d+")


def normalise(texte: str) -> str:
    """Minuscules, sans accents ni espaces, apostrophes et tirets unifiés.

    « 1 284 516,40 € » devient « 1284516,40€ ».
    """
    return re.sub(r"\s+", "", normalise_lisible(texte))


def canonique(texte: str) -> str:
    """Comme `normalise`, avec les formulations équivalentes ramenées à une seule.

    Dates en jj/mm/aaaa (« 10 octobre 2022 », « 2022-10-10 », « 10.10.2022 »), montants sans
    séparateur de milliers ni décimales nulles (« 186 000,00 € » et « 186.000 € » donnent
    « 186000€ »), « & » lu « et ».
    """
    return re.sub(r"\s+", "", canonique_lisible(texte))


def canonique_lisible(texte: str) -> str:
    """Comme `canonique`, en gardant les espaces entre les mots (et donc entre les nombres)."""
    texte = normalise_lisible(texte).replace("&", " et ")
    texte = _DATE_EN_LETTRES.sub(lambda m: f"{int(m[1]):02d}/{_MOIS[m[2]]:02d}/{m[3]}", texte)
    texte = _DATE_ISO.sub(lambda m: f"{m[3]}/{m[2]}/{m[1]}", texte)
    texte = _DATE_POINTS.sub(lambda m: f"{int(m[1]):02d}/{int(m[2]):02d}/{m[3]}", texte)
    return _MONTANT.sub(_montant, texte)


def _montant(m: re.Match[str]) -> str:
    entier, _, decimales = m[0].partition(",")
    entier = re.sub(r"[ .]", "", entier)
    decimales = decimales.rstrip("0")
    return f"{entier},{decimales}" if decimales else entier


def _present(element: str, reponse: str) -> bool:
    """Un élément est présent si l'une de ses variantes (séparées par « | ») l'est, à la lettre
    près ou sous une formulation équivalente (voir `canonique`).

    Un nombre n'est pas reconnu à l'intérieur d'un autre : « 31 » n'est pas dans « 2031 », ni
    « 200 000 » dans « 1 200 000 ». Il l'est devant une virgule ou une unité (« 45 245 377 »
    dans « 45 245 377,45 € »).
    """
    texte = canonique_lisible(reponse)
    return any(_motif(v).search(texte) for v in element.split("|") if canonique(v))


def _motif(variante: str) -> re.Pattern[str]:
    """Expression de la variante canonique : espaces libres entre les caractères, sauf entre
    deux chiffres (les montants sont déjà recollés), et pas de chiffre collé aux extrémités."""
    v = canonique(variante)
    morceaux = [re.escape(v[0])]
    for avant, apres in zip(v, v[1:], strict=False):
        morceaux.append("" if avant.isdigit() and apres.isdigit() else r"\s*")
        morceaux.append(re.escape(apres))
    debut = r"(?<!\d)" if v[0].isdigit() else ""
    fin = r"(?!\d)" if v[-1].isdigit() else ""
    return re.compile(debut + "".join(morceaux) + fin)


def justesse_exacte(reponse: str, alternatives: list[list[str]]) -> float:
    """Part des éléments attendus présents, pour la meilleure des alternatives."""
    alternatives = [alt for alt in alternatives if alt]
    if not alternatives:
        return 1.0
    return max(sum(_present(e, reponse) for e in alt) / len(alt) for alt in alternatives)


def contient_interdit(reponse: str, interdits: list[str]) -> list[str]:
    return [i for i in interdits if _present(i, reponse)]


def est_abstention(reponse: str) -> bool:
    return bool(_ABSTENTION.search(normalise_lisible(reponse)))


def normalise_lisible(texte: str) -> str:
    """Comme `normalise`, en gardant les espaces (pour les expressions régulières)."""
    texte = unicodedata.normalize("NFKD", texte.lower())
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    texte = texte.replace("’", "'").translate(_TIRETS)
    return re.sub(r"\s+", " ", texte)


@dataclass
class ScoreSources:
    precision: float
    rappel: float
    hors_sujet: list[str] = field(default_factory=list)


def score_sources(renvoyees: list[str], attendues: list[str], acceptees: list[str]) -> ScoreSources:
    """Précision : part des sources renvoyées qui sont attendues ou acceptées.
    Rappel : part des sources attendues qui sont renvoyées."""
    autorisees = set(attendues) | set(acceptees)
    if not renvoyees:
        return ScoreSources(
            precision=1.0 if not attendues else 0.0, rappel=0.0 if attendues else 1.0
        )
    hors_sujet = [s for s in renvoyees if s not in autorisees]
    precision = 1 - len(hors_sujet) / len(renvoyees)
    rappel = len(set(renvoyees) & set(attendues)) / len(attendues) if attendues else 1.0
    return ScoreSources(
        precision=round(precision, 3), rappel=round(rappel, 3), hors_sujet=hors_sujet
    )


def score_abstention(reponse: str, confiance: float | None) -> float:
    """1 si l'assistant dit ne pas savoir ET n'affiche pas d'indice de confiance, 0,5 s'il ne fait
    que l'un des deux, 0 sinon."""
    return (est_abstention(reponse) + (confiance is None)) / 2
