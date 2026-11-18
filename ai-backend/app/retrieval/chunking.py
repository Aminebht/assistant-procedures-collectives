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


@dataclass(frozen=True)
class Tableau:
    """Un tableau lu cellule par cellule : une ligne de texte par ligne du tableau, ses cellules
    séparées par « | », et la première ligne pour en-tête."""

    entete: str
    lignes: tuple[str, ...]

    def texte(self, lignes: tuple[str, ...] | None = None) -> str:
        return "\n".join([self.entete, *(self.lignes if lignes is None else lignes)])


Bloc = str | Tableau


def chunk_text(text: str, max_chars: int = 700, overlap: int = 100) -> list[str]:
    """Regroupe les paragraphes d'un texte (séparés par une ligne vide) en passages."""
    return chunk_blocs(text.split("\n\n"), max_chars, overlap)


def chunk_blocs(blocs: list[Bloc], max_chars: int = 700, overlap: int = 100) -> list[str]:
    """Regroupe paragraphes et tableaux en passages d'au plus `max_chars` caractères.

    Un paragraphe trop long est coupé entre ses phrases ; une phrase trop longue, entre ses mots,
    avec `overlap` caractères repris d'un morceau au suivant. Jamais au milieu d'un mot. Un
    tableau trop long est coupé entre ses lignes, et chaque morceau commence par son en-tête.
    """
    # (séparateur, morceau) : les phrases d'un même paragraphe restent sur une ligne ; un
    # paragraphe ou un morceau de tableau en ouvre une.
    morceaux: list[tuple[str, str]] = []
    for bloc in blocs:
        if isinstance(bloc, Tableau):
            morceaux += [("\n", t) for t in _tranches(bloc, max_chars)]
            continue
        paragraph = " ".join(bloc.split())
        if not paragraph:
            continue
        pieces = (
            [paragraph] if len(paragraph) <= max_chars else _morceaux(paragraph, max_chars, overlap)
        )
        morceaux += [(" " if k else "\n", piece) for k, piece in enumerate(pieces)]

    chunks: list[str] = []
    current = ""
    for separateur, piece in morceaux:
        candidate = f"{current}{separateur}{piece}" if current else piece
        if len(candidate) > max_chars and current:
            chunks.append(current)
            current = piece
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def _tranches(tableau: Tableau, max_chars: int) -> list[str]:
    """Le tableau entier s'il tient, sinon des groupes de lignes, chacun sous l'en-tête. Une ligne
    plus longue qu'un passage reste entière : la couper la séparerait de ce qu'elle décrit."""
    tranches: list[str] = []
    groupe: tuple[str, ...] = ()
    for ligne in tableau.lignes:
        if groupe and len(tableau.texte((*groupe, ligne))) > max_chars:
            tranches.append(tableau.texte(groupe))
            groupe = ()
        groupe = (*groupe, ligne)
    tranches.append(tableau.texte(groupe))
    return tranches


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
            passages.extend(Passage(page_number, c) for c in chunk_blocs(page_blocs(page)))
    return passages


# Bandeau répété en haut de chaque page (« DOCUMENT FICTIF »). Le bas de
# page, lui, porte de l'information (« Faits publics : BODACC, annonce publiée le 10/08/2022 ») :
# il est gardé.
MARGE_HAUTE = 50.0
# Deux lignes séparées de plus que cette part de leur hauteur : deux paragraphes. Un titre suivi
# de son texte reste avec lui.
ECART_PARAGRAPHE = 0.6

# Un mot de la page : (x0, y0, x1, y1, texte, ...), comme `page.get_text("words")`.
Mot = tuple


def page_text(page: pymupdf.Page) -> str:
    """Le texte d'une page tel que le découpage le lit (voir `page_blocs`)."""
    return "\n\n".join(b.texte() if isinstance(b, Tableau) else b for b in page_blocs(page))


def page_blocs(page: pymupdf.Page) -> list[Bloc]:
    """Paragraphes et tableaux d'une page, dans l'ordre de lecture, sans le texte incliné ni le
    bandeau.

    Un filigrane en diagonale glisse ses lettres dans les lignes qu'il traverse quand le texte est
    lu par position (« 1 650test000 € ») : les mots des lignes qui ne sont pas horizontales sont
    écartés. Les tableaux (`find_tables`, sur les traits de la page) sont lus cellule par cellule :
    lu par lignes, le texte d'une cellule sur deux lignes se mêle à celui des cellules voisines.
    Les autres mots sont regroupés en lignes, et les lignes en paragraphes.
    """
    exclues = {
        (bloc["number"], i)
        for bloc in page.get_text("dict", flags=TEXT_FLAGS)["blocks"]
        for i, ligne in enumerate(bloc.get("lines", []))
        if ligne["dir"] != (1.0, 0.0) or ligne["bbox"][3] < MARGE_HAUTE
    }
    mots = [w for w in page.get_text("words", flags=TEXT_FLAGS) if (w[5], w[6]) not in exclues]

    blocs: list[tuple[float, Bloc]] = []
    for table in page.find_tables().tables:
        cadre = pymupdf.Rect(table.bbox)
        lignes = []
        for rang in table.rows:
            cellules = [_texte(_dans(mots, pymupdf.Rect(c))) for c in rang.cells if c]
            if any(cellules):
                lignes.append(" | ".join(c for c in cellules if c))
        if len(lignes) >= 2:
            blocs.append((cadre.y0, Tableau(lignes[0], tuple(lignes[1:]))))
            mots = [m for m in mots if _centre(m) not in cadre]

    lignes = _lignes(mots)
    paragraphe: list[dict] = []
    for i, ligne in enumerate(lignes):
        if paragraphe:
            avant = lignes[i - 1]
            if ligne["haut"] - avant["bas"] > ECART_PARAGRAPHE * (avant["bas"] - avant["haut"]):
                blocs.append((paragraphe[0]["haut"], "\n".join(_ligne(x) for x in paragraphe)))
                paragraphe = []
        paragraphe.append(ligne)
    if paragraphe:
        blocs.append((paragraphe[0]["haut"], "\n".join(_ligne(x) for x in paragraphe)))
    return [bloc for _, bloc in sorted(blocs, key=lambda b: b[0])]


def _centre(mot: Mot) -> pymupdf.Point:
    return pymupdf.Point((mot[0] + mot[2]) / 2, (mot[1] + mot[3]) / 2)


def _dans(mots: list[Mot], cadre: pymupdf.Rect) -> list[Mot]:
    return [m for m in mots if _centre(m) in cadre]


def _lignes(mots: list[Mot]) -> list[dict]:
    """Lignes visuelles : des mots dont le milieu est à la même hauteur, d'un bloc ou d'un autre."""
    lignes: list[dict] = []
    for x0, y0, _x1, y1, mot, *_ in sorted(mots, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
        milieu, hauteur = (y0 + y1) / 2, y1 - y0
        if lignes and abs(milieu - lignes[-1]["milieu"]) < hauteur / 2:
            lignes[-1]["mots"].append((x0, mot))
            lignes[-1]["bas"] = max(lignes[-1]["bas"], y1)
        else:
            lignes.append({"milieu": milieu, "haut": y0, "bas": y1, "mots": [(x0, mot)]})
    return lignes


def _ligne(ligne: dict) -> str:
    return " ".join(mot for _, mot in sorted(ligne["mots"]))


def _texte(mots: list[Mot]) -> str:
    return " ".join(_ligne(ligne) for ligne in _lignes(mots))
