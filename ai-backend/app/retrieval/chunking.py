"""Découpage du texte d'une page en passages de taille bornée."""

import re
from dataclasses import dataclass

import pymupdf

# Options d'extraction par défaut, sans conserver les ligatures (« ﬁ » devient « fi »).
TEXT_FLAGS = pymupdf.TEXT_PRESERVE_WHITESPACE | pymupdf.TEXT_MEDIABOX_CLIP


@dataclass(frozen=True)
class Passage:
    page: int
    text: str


def chunk_text(text: str, max_chars: int = 700, overlap: int = 100) -> list[str]:
    """Regroupe les paragraphes en passages d'au plus `max_chars` caractères.

    Un paragraphe trop long est coupé entre ses phrases ; une phrase trop longue, entre ses mots,
    avec `overlap` caractères repris d'un morceau au suivant. Jamais au milieu d'un mot.
    """
    paragraphs = [" ".join(p.split()) for p in text.split("\n\n")]
    chunks: list[str] = []
    current = ""
    for paragraph in filter(None, paragraphs):
        pieces = (
            [paragraph] if len(paragraph) <= max_chars else _morceaux(paragraph, max_chars, overlap)
        )
        for k, piece in enumerate(pieces):
            # Les phrases d'un même paragraphe restent sur une ligne ; un paragraphe en ouvre une.
            candidate = f"{current}{' ' if k else chr(10)}{piece}" if current else piece
            if len(candidate) > max_chars:
                chunks.append(current)
                current = piece
            else:
                current = candidate
    if current:
        chunks.append(current)
    return chunks


# Fin de phrase : ponctuation finale, espace, puis majuscule, chiffre ou guillemet. Pas après une
# abréviation (« art. L. 622-24 », « M. Martin », « n° 3 ») : le mot qui précède est vérifié.
_FIN_DE_PHRASE = re.compile(r"[.!?…]\s+(?=[A-ZÀ-ÖØ-Ý0-9«(])")
_ABREVIATIONS = {"art", "al", "cf", "mme", "mlle", "me", "mm", "p", "pp", "n°", "no", "etc", "ex"}


def phrases(paragraph: str) -> list[str]:
    morceaux, debut = [], 0
    for fin in _FIN_DE_PHRASE.finditer(paragraph):
        mot = paragraph[debut : fin.start()].rsplit(" ", 1)[-1]
        if len(mot) <= 1 or mot.lower() in _ABREVIATIONS:
            continue
        morceaux.append(paragraph[debut : fin.start() + 1])
        debut = fin.end()
    morceaux.append(paragraph[debut:])
    return [m for m in morceaux if m]


def _morceaux(paragraph: str, max_chars: int, overlap: int) -> list[str]:
    """Les phrases d'un paragraphe trop long ; une phrase trop longue, en fenêtres de mots."""
    resultat: list[str] = []
    for phrase in phrases(paragraph):
        if len(phrase) <= max_chars:
            resultat.append(phrase)
            continue
        fenetre: list[str] = []
        # Un « mot » plus long qu'un passage (une adresse) est coupé en tranches, pas tronqué.
        mots = (
            m[i : i + max_chars] for m in phrase.split(" ") for i in range(0, len(m), max_chars)
        )
        for mot in mots:
            if fenetre and len(" ".join([*fenetre, mot])) > max_chars:
                resultat.append(" ".join(fenetre))
                # Reprise des derniers mots, pour qu'une idée coupée se lise des deux côtés.
                reprise: list[str] = []
                while fenetre and len(" ".join([fenetre[-1], *reprise])) <= overlap:
                    reprise.insert(0, fenetre.pop())
                fenetre = reprise
            fenetre.append(mot)
        resultat.append(" ".join(fenetre))
    return resultat


def pdf_passages(path: str) -> list[Passage]:
    """Passages d'un PDF, page par page. Seul le texte est lu : les images sont ignorées."""
    passages: list[Passage] = []
    with pymupdf.open(path) as doc:
        for page_number, page in enumerate(doc, start=1):
            passages.extend(Passage(page_number, chunk) for chunk in chunk_text(page_text(page)))
    return passages


# Bandeau répété en haut de chaque page (« DOCUMENT FICTIF »). Le bas de
# page, lui, porte de l'information (« Faits publics : BODACC, annonce publiée le 10/08/2022 ») :
# il est gardé.
MARGE_HAUTE = 50.0
# Deux lignes séparées de plus que cette part de leur hauteur : deux paragraphes. Un titre suivi
# de son texte, ou deux lignes d'un tableau, restent ensemble.
ECART_PARAGRAPHE = 0.6


def page_text(page: pymupdf.Page) -> str:
    """Texte d'une page, lignes dans l'ordre de lecture, sans le texte incliné ni le bandeau.

    Un filigrane en diagonale glisse ses lettres dans les lignes qu'il traverse quand le texte est
    lu par position (« 1 650test000 € ») : les mots des lignes qui ne sont pas horizontales sont
    écartés, puis les mots restants sont regroupés en lignes, et les lignes en paragraphes.
    """
    exclues = {
        (bloc["number"], i)
        for bloc in page.get_text("dict", flags=TEXT_FLAGS)["blocks"]
        for i, ligne in enumerate(bloc.get("lines", []))
        if ligne["dir"] != (1.0, 0.0) or ligne["bbox"][3] < MARGE_HAUTE
    }
    mots = [w for w in page.get_text("words", flags=TEXT_FLAGS) if (w[5], w[6]) not in exclues]
    mots.sort(key=lambda w: ((w[1] + w[3]) / 2, w[0]))

    # Une ligne visuelle : des mots dont le milieu est à la même hauteur, d'un bloc ou d'un autre
    # (les cellules d'une même ligne de tableau sont des blocs distincts).
    lignes: list[dict] = []
    for x0, y0, _x1, y1, mot, *_ in mots:
        milieu, hauteur = (y0 + y1) / 2, y1 - y0
        if lignes and abs(milieu - lignes[-1]["milieu"]) < hauteur / 2:
            lignes[-1]["mots"].append((x0, mot))
            lignes[-1]["bas"] = max(lignes[-1]["bas"], y1)
        else:
            lignes.append({"milieu": milieu, "haut": y0, "bas": y1, "mots": [(x0, mot)]})

    morceaux: list[str] = []
    for i, ligne in enumerate(lignes):
        if i:
            avant = lignes[i - 1]
            ecart = ligne["haut"] - avant["bas"]
            morceaux.append(
                "\n\n" if ecart > ECART_PARAGRAPHE * (avant["bas"] - avant["haut"]) else "\n"
            )
        morceaux.append(" ".join(mot for _, mot in sorted(ligne["mots"])))
    return "".join(morceaux)
