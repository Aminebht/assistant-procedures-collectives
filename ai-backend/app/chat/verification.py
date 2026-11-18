"""Indice de vérification d'une réponse, sans LLM : la part de ses montants et de ses dates que
l'on retrouve dans les extraits cités.

Il remplace la moyenne des scores de similarité, qui mesurait la ressemblance des textes et non
la justesse : une réponse juste à une question courte s'affichait « faible ».

Comptent : les montants (séparateur de milliers, décimales, ou M€ / millions) et les dates
(« 15/10/2025 », « 15 octobre 2025 »). Ne comptent pas : les années seules, les petits nombres
et les pourcentages, trop ambigus. Un montant arrondi se retrouve dans la pièce à sa précision
près : « 342,8 M€ » correspond à « 342 812 456 € ». Un chiffre calculé par le LLM (une
différence, un total) n'est pas dans les pièces : il fait baisser l'indice, et c'est voulu,
l'AJ doit le vérifier.
"""

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal

_MOIS = (
    "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre".split()
)
_DATE_CHIFFRES = re.compile(r"\b(\d{1,2})[/.](\d{1,2})[/.](\d{4})\b")
_DATE_LETTRES = re.compile(r"\b(\d{1,2})(?:er)?\s+(" + "|".join(_MOIS) + r")\s+(\d{4})\b")
# Un nombre à la française, puis son unité éventuelle. Les dates sont retirées avant.
_MONTANT = re.compile(
    r"(?<![\d,.])(?P<nombre>\d{1,3}(?:[   .]\d{3})+(?:,\d+)?|\d+,\d+|\d+)"
    r"(?![\d,])(?:\s*(?P<unite>%|m€|millions?|md€|milliards?|k€))?"
)
_MULTIPLICATEURS = {
    "m€": Decimal(10**6),
    "million": Decimal(10**6),
    "millions": Decimal(10**6),
    "md€": Decimal(10**9),
    "milliard": Decimal(10**9),
    "milliards": Decimal(10**9),
    "k€": Decimal(10**3),
}


@dataclass(frozen=True)
class Chiffre:
    valeur: Decimal | tuple[int, int, int]  # montant, ou date (année, mois, jour)
    tolerance: Decimal = Decimal(0)  # demi-unité du dernier chiffre écrit
    # Écrit comme un montant (séparateur de milliers, décimales, unité) ou date : vérifiable.
    # Un entier nu (« 2021 », « 48 mois ») ne l'est pas.
    explicite: bool = True


def indice(reponse: str, extraits: list[str]) -> float | None:
    """Part des montants et dates de la réponse retrouvés dans les extraits ; None s'il n'y en
    a aucun à vérifier."""
    chiffres = chiffres_verifiables(_sans_renvois(reponse))
    if not chiffres:
        return None
    sources = [c for texte in extraits for c in tous_les_chiffres(texte)]
    retrouves = sum(any(_correspond(c, s) for s in sources) for c in chiffres)
    return round(retrouves / len(chiffres), 3)


def chiffres_verifiables(texte: str) -> list[Chiffre]:
    """Montants et dates d'un texte, sans années seules, petits nombres ni pourcentages."""
    return [c for c in tous_les_chiffres(texte) if c.explicite]


def tous_les_chiffres(texte: str) -> list[Chiffre]:
    texte = _normalise(texte)
    chiffres = []
    for jour, mois, annee in _DATE_CHIFFRES.findall(texte):
        chiffres.append(Chiffre((int(annee), int(mois), int(jour))))
    for jour, mois, annee in _DATE_LETTRES.findall(texte):
        chiffres.append(Chiffre((int(annee), _MOIS.index(mois) + 1, int(jour))))
    texte = _DATE_LETTRES.sub(" ", _DATE_CHIFFRES.sub(" ", texte))
    for match in _MONTANT.finditer(texte):
        if match["unite"] == "%":
            continue
        brut = match["nombre"]
        entier, _, decimales = re.sub(r"[   .]", "", brut).partition(",")
        valeur = Decimal(f"{entier}.{decimales}" if decimales else entier)
        multiplicateur = _MULTIPLICATEURS.get(match["unite"] or "", Decimal(1))
        pas = Decimal(1).scaleb(-len(decimales)) * multiplicateur
        explicite = brut != entier or bool(decimales) or match["unite"] is not None
        chiffres.append(Chiffre(valeur * multiplicateur, tolerance=pas / 2, explicite=explicite))
    return chiffres


def _correspond(chiffre: Chiffre, source: Chiffre) -> bool:
    if isinstance(chiffre.valeur, tuple) or isinstance(source.valeur, tuple):
        return chiffre.valeur == source.valeur
    return abs(chiffre.valeur - source.valeur) <= max(chiffre.tolerance, Decimal("0.005"))


def _sans_renvois(texte: str) -> str:
    """Retire les renvois « [1] » ajoutés par les citations : ce ne sont pas des chiffres."""
    return re.sub(r"\[\d+\]", " ", texte)


def _normalise(texte: str) -> str:
    """Minuscules, sans accents, blancs ramenés à une espace : un PDF coupe parfois un montant
    en fin de ligne (« 84\\n000,00 € »)."""
    texte = unicodedata.normalize("NFKD", texte.lower())
    return " ".join("".join(c for c in texte if not unicodedata.combining(c)).split())
