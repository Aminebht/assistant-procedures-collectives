"""Vecteur creux « sac de mots » haché, utilisé quand aucun embedding dense n'est disponible
(mode stub). Qdrant y applique une pondération IDF : on obtient un BM25 simplifié.
"""

import re
import unicodedata
import zlib
from collections import Counter

# Taille de l'espace de hachage : assez grande pour que les collisions soient rares.
_DIMENSION = 2**20

_TOKEN = re.compile(r"[a-z0-9]+")

_STOPWORDS = frozenset(
    "a au aux avec ce ces dans de des du elle en et est il ils la le les leur lui ma mais me "
    "meme mes moi mon ne nos notre nous on ou par pas pour qu que qui sa se ses son sur ta te "
    "tes toi ton tu un une vos votre vous c d j l m n s t y ete etre avoir quel quelle quels "
    "quelles est sont".split()
)


def tokenize(text: str) -> list[str]:
    folded = unicodedata.normalize("NFKD", text.lower())
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    return [t for t in _TOKEN.findall(folded) if t not in _STOPWORDS and len(t) > 1]


def sparse_vector(text: str) -> tuple[list[int], list[float]]:
    """Indices et poids (fréquence du terme) du texte."""
    counts = Counter(zlib.crc32(token.encode()) % _DIMENSION for token in tokenize(text))
    indices = sorted(counts)
    return indices, [float(counts[i]) for i in indices]
