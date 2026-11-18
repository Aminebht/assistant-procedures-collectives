"""Sources d'une réponse : les extraits que le LLM cite, et non tous ceux qu'il a reçus.

Le LLM cite « (Extrait N) » (consigne de `prompt.py`). On en tire les pièces citées, avec leurs
pages, et on remplace chaque citation par un renvoi numéroté « [1] » qui correspond à la liste
des sources affichée : l'AJ ne voit jamais les numéros d'extraits de l'invite.

Les renvois ne reprennent pas le nom des pièces dans le texte : un nom de fichier contient des
noms de villes ou de créanciers, qui feraient croire que la réponse les mentionne.
"""

import re
import unicodedata
from dataclasses import dataclass

from app.chat.schemas import Source
from app.retrieval.search import Hit

# « (Extrait 7) », « (extrait 1, 2) », « Extraits 7 et 8 », « Extraits 2 à 4 ». Les tirets
# d'intervalle : trait d'union, insécable (U+2011, fréquent chez gpt-oss), demi-cadratin, etc.
_TIRET = "-\u2010\u2011\u2012\u2013\u2014"
_CITATION = re.compile(
    r"(?P<ouvrante>\(\s*)?\b[Ee]xtraits?\s+"
    r"(?P<numeros>\d+(?:\s*(?:,|et|&|à|[" + _TIRET + r"])\s*\d+)*)"
    r"(?P<fermante>\s*\))?"
)
_NUMERO = re.compile(r"(\d+)\s*(?:(?:à|[" + _TIRET + r"])\s*(\d+))?")

# Formulations d'abstention, lues seulement quand la réponse ne cite aucun extrait : une réponse
# citée qui dit « le lot 12 ne figure pas parmi les baux sous-loués » n'est pas une abstention.
_ABSTENTION = re.compile(
    r"ne trouve pas|n'ai pas trouve|aucune information|pas d'information|ne dispose pas|"
    r"ne figure pas|ne contient pas|ne permet(tent)? pas|ne mentionne"
)


# « (fiche du dossier) » : une information tirée de la fiche de la plateforme, pas d'une pièce.
_FICHE = re.compile(r"\(\s*fiche du dossier\s*\)", re.I)


@dataclass(frozen=True)
class Citations:
    texte: str  # la réponse, citations remplacées par des renvois [1], [2]…
    sources: list[Source]  # les pièces citées, dans l'ordre des renvois
    extraits: list[Hit]  # les extraits cités, dans l'ordre de l'invite


def citer(reponse: str, hits: list[Hit]) -> Citations:
    """Pièces citées par la réponse (`hits` : les extraits, dans l'ordre de l'invite)."""
    renvois: dict[str, int] = {}  # pièce → numéro de renvoi
    noms: dict[str, str] = {}
    pages: dict[str, set[int]] = {}
    cites: set[int] = set()
    plateforme: list[int] = []

    def remplacer(match: re.Match[str]) -> str:
        numeros = []
        for rang in _rangs(match["numeros"]):
            if not 1 <= rang <= len(hits):
                continue  # numéro inventé : ignoré
            hit = hits[rang - 1]
            cites.add(rang)
            for document_id, nom_fichier in (
                (hit.document_id, hit.nom_fichier),
                *hit.autres_pieces,
            ):
                if not document_id:
                    plateforme.append(rang)  # données de la plateforme : citées, sans pièce
                    continue
                noms.setdefault(document_id, nom_fichier)
                renvoi = renvois.setdefault(document_id, len(renvois) + 1)
                pages.setdefault(document_id, set()).add(hit.page)
                if renvoi not in numeros:
                    numeros.append(renvoi)
        if not numeros and plateforme and any(r in plateforme for r in _rangs(match["numeros"])):
            return "(données de la plateforme)"
        if not numeros:
            return match[0]
        texte = "".join(f"[{n}]" for n in numeros)
        # Parenthèses gardées si une seule des deux appartient à la citation.
        if match["ouvrante"] and not match["fermante"]:
            return f"({texte}"
        if match["fermante"] and not match["ouvrante"]:
            return f"{texte})"
        return texte

    texte = _CITATION.sub(remplacer, reponse)
    sources = [
        Source(document_id=doc, nom_fichier=noms[doc], pages=sorted(pages[doc]))
        for doc in sorted(renvois, key=renvois.__getitem__)
    ]
    extraits = [hits[rang - 1] for rang in sorted(cites)]
    return Citations(texte=texte, sources=sources, extraits=extraits)


def cite_fiche(reponse: str) -> bool:
    return bool(_FICHE.search(reponse))


def est_abstention(reponse: str) -> bool:
    texte = unicodedata.normalize("NFKD", reponse.lower().replace("’", "'"))
    return bool(_ABSTENTION.search("".join(c for c in texte if not unicodedata.combining(c))))


def _rangs(numeros: str) -> list[int]:
    """« 1, 2 et 4 » donne [1, 2, 4] ; « 2 à 4 » donne [2, 3, 4]."""
    rangs: list[int] = []
    for debut, fin in _NUMERO.findall(numeros):
        rangs.extend(range(int(debut), int(fin or debut) + 1))
    return rangs
