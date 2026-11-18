"""Découpage du texte d'une page en passages de taille bornée."""

from dataclasses import dataclass

import pymupdf

# Options d'extraction par défaut, sans conserver les ligatures (« ﬁ » devient « fi »).
TEXT_FLAGS = pymupdf.TEXT_PRESERVE_WHITESPACE | pymupdf.TEXT_MEDIABOX_CLIP


@dataclass(frozen=True)
class Passage:
    page: int
    text: str


def chunk_text(text: str, max_chars: int = 700, overlap: int = 100) -> list[str]:
    """Coupe sur les paragraphes ; un paragraphe trop long est coupé en fenêtres glissantes."""
    paragraphs = [" ".join(p.split()) for p in text.split("\n\n")]
    paragraphs = [p for p in paragraphs if p]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        if len(paragraph) > max_chars:
            if current:
                chunks.append(current)
                current = ""
            step = max_chars - overlap
            chunks.extend(paragraph[i : i + max_chars] for i in range(0, len(paragraph), step))
            continue
        candidate = f"{current}\n{paragraph}" if current else paragraph
        if len(candidate) > max_chars:
            chunks.append(current)
            current = paragraph
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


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
