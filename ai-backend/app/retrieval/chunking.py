"""Découpage du texte d'une page en passages de taille bornée."""

import re
from dataclasses import dataclass

import pymupdf

from app.ocr import OcrProvider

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
    # Une mention répétée en tête de chaque morceau (tableau lu par OCR).
    note: str = ""

    def texte(self, lignes: tuple[str, ...] | None = None) -> str:
        debut = [self.note, self.entete] if self.note else [self.entete]
        return "\n".join([*debut, *(self.lignes if lignes is None else lignes)])


@dataclass(frozen=True)
class Titre:
    """Un titre de la pièce : niveau 1 pour la pièce, 2 pour une section, 3 pour une
    sous-section."""

    niveau: int
    texte: str


Bloc = str | Tableau | Titre


def chunk_text(text: str, max_chars: int = 700, overlap: int = 100) -> list[str]:
    """Regroupe les paragraphes d'un texte (séparés par une ligne vide) en passages."""
    return chunk_blocs(text.split("\n\n"), max_chars, overlap)


def chunk_blocs(
    blocs: list[Bloc],
    max_chars: int = 700,
    overlap: int = 100,
    contexte: list[Titre] | None = None,
) -> list[str]:
    """Regroupe paragraphes et tableaux en passages d'au plus `max_chars` caractères.

    Un paragraphe trop long est coupé entre ses phrases ; une phrase trop longue, entre ses mots,
    avec `overlap` caractères repris d'un morceau au suivant. Jamais au milieu d'un mot. Un
    tableau trop long est coupé entre ses lignes, et chaque morceau commence par son en-tête.

    Chaque passage commence par son contexte : le titre de la pièce et celui de la section en
    cours (« Rapport du mandataire sur les offres › 3. Les offres reçues »), sans répéter un titre
    qui ouvre déjà le passage. Un passage du milieu d'une pièce dit ainsi d'où il vient, pour la
    recherche comme pour le LLM. `contexte` (les titres en cours) passe d'une page à la suivante.
    """
    titres = contexte if contexte is not None else []
    # (séparateur, texte, contexte du morceau, est un titre) : les phrases d'un même paragraphe
    # restent sur une ligne ; un paragraphe, un titre ou un morceau de tableau en ouvre une.
    morceaux: list[tuple[str, str, str, bool]] = []
    for bloc in blocs:
        if isinstance(bloc, Titre):
            # Un titre qui ouvre un passage remplace sa section, et celles de même niveau.
            parents = [t for t in titres if t.niveau < bloc.niveau]
            morceaux.append(("\n", bloc.texte, _chemin(parents), True))
            titres[:] = [*parents, bloc]
            continue
        if isinstance(bloc, Tableau):
            morceaux += [("\n", t, _chemin(titres), False) for t in _tranches(bloc, max_chars)]
            continue
        paragraph = " ".join(bloc.split())
        if not paragraph:
            continue
        pieces = (
            [paragraph] if len(paragraph) <= max_chars else _morceaux(paragraph, max_chars, overlap)
        )
        chemin = _chemin(titres)
        morceaux += [(" " if k else "\n", piece, chemin, False) for k, piece in enumerate(pieces)]

    chunks: list[str] = []
    courant: list[tuple[str, str, str, bool]] = []

    def longueur(liste: list) -> int:
        return len("".join(sep + texte for sep, texte, _, _ in liste)) - 1

    def emettre(liste: list) -> None:
        corps = liste[0][1] + "".join(sep + texte for sep, texte, _, _ in liste[1:])
        chunks.append(f"{liste[0][2]}\n{corps}" if liste[0][2] else corps)

    for morceau in morceaux:
        if courant and longueur([*courant, morceau]) > max_chars:
            # Un titre en fin de passage partirait sans son texte : il ouvre le suivant. Pas de
            # passage fait seulement de titres : ils restent avec leur texte, quitte à dépasser.
            suite = []
            while courant and courant[-1][3]:
                suite.insert(0, courant.pop())
            if courant:
                emettre(courant)
            courant = suite
        courant.append(morceau)
    if courant:
        emettre(courant)
    return chunks


def _chemin(titres: list[Titre]) -> str:
    # « › » : les titres eux-mêmes contiennent des tirets (« Article 4 — Loyer »).
    return " › ".join(t.texte for t in titres)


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


def pdf_passages(path: str, ocr: OcrProvider | None = None) -> list[Passage]:
    """Passages d'un PDF, page par page. Les images ne sont lues qu'avec un OCR."""
    passages: list[Passage] = []
    contexte: list[Titre] = []  # titres en cours, d'une page à la suivante
    with pymupdf.open(path) as doc:
        for page_number, page in enumerate(doc, start=1):
            chunks = chunk_blocs(page_blocs(page, ocr), contexte=contexte)
            passages.extend(Passage(page_number, c) for c in chunks)
    return passages


# Bandeau répété en haut de chaque page (« DOCUMENT FICTIF »). Le bas de
# page, lui, porte de l'information (« Faits publics : BODACC, annonce publiée le 10/08/2022 ») :
# il est gardé.
MARGE_HAUTE = 50.0
# Deux lignes séparées de plus que cette part de leur hauteur : deux paragraphes. Un titre suivi
# de son texte reste avec lui.
ECART_PARAGRAPHE = 0.6

# Un titre est en gras et plus grand que le texte courant (10 pt) : 15 pt pour la pièce, 12 pour
# une section, 10,5 pour une sous-section.
TAILLE_TITRE = 10.4

# Image lue par OCR : assez grande pour porter du texte, rendue assez fine pour le lire.
LARGEUR_IMAGE, HAUTEUR_IMAGE, RESOLUTION_OCR = 100.0, 50.0, 200
NOTE_OCR = "Texte lu par OCR sur une image (page scannée) : à vérifier sur la pièce."
_SEPARATION = re.compile(r"^[\s|:+-]+$")


def blocs_ocr(texte: str) -> list[Bloc]:
    """Le texte rendu par l'OCR en blocs : des lignes « a | b » qui se suivent font un tableau
    (première ligne en en-tête), le reste des paragraphes ; chaque bloc porte `NOTE_OCR`.

    Tolère un tableau Markdown (« | a | b | », ligne « |---| ») et un bloc ``` autour.
    """
    blocs: list[Bloc] = []
    tableau: list[str] = []
    paragraphe: list[str] = []

    def clore() -> None:
        if tableau:
            blocs.append(Tableau(tableau[0], tuple(tableau[1:]), note=NOTE_OCR))
            tableau.clear()
        if paragraphe:
            blocs.append("\n".join([NOTE_OCR, *paragraphe]))
            paragraphe.clear()

    for brute in texte.splitlines():
        ligne = brute.strip()
        if ligne.startswith("```") or (ligne and "|" in ligne and _SEPARATION.match(ligne)):
            continue
        if "|" in ligne:
            if paragraphe:
                clore()
            cellules = [c.strip() for c in ligne.strip("|").split("|")]
            tableau.append(" | ".join(cellules))
        elif ligne:
            if tableau:
                clore()
            paragraphe.append(ligne)
        else:
            clore()
    clore()
    return blocs


# Un mot de la page : (x0, y0, x1, y1, texte, ...), comme `page.get_text("words")`.
Mot = tuple


def page_text(page: pymupdf.Page, ocr: OcrProvider | None = None) -> str:
    """Le texte d'une page tel que le découpage le lit (voir `page_blocs`)."""
    return "\n\n".join(
        b if isinstance(b, str) else b.texte() if isinstance(b, Tableau) else b.texte
        for b in page_blocs(page, ocr)
    )


def page_blocs(page: pymupdf.Page, ocr: OcrProvider | None = None) -> list[Bloc]:
    """Paragraphes et tableaux d'une page, dans l'ordre de lecture, sans le texte incliné ni le
    bandeau.

    Un filigrane en diagonale glisse ses lettres dans les lignes qu'il traverse quand le texte est
    lu par position (« 1 650test000 € ») : les mots des lignes qui ne sont pas horizontales sont
    écartés. Les tableaux (`find_tables`, sur les traits de la page) sont lus cellule par cellule :
    lu par lignes, le texte d'une cellule sur deux lignes se mêle à celui des cellules voisines.
    Les autres mots sont regroupés en lignes, et les lignes en paragraphes ; une ligne en gras,
    plus grande que le texte courant, est un titre. Avec un `ocr`, une image sans texte par-dessus
    (page scannée) est lue, et son texte entre à sa place, marqué comme lu par OCR.
    """
    exclues: set[tuple[int, int]] = set()
    niveaux: dict[tuple[int, int], int] = {}
    for bloc in page.get_text("dict", flags=TEXT_FLAGS)["blocks"]:
        for i, ligne in enumerate(bloc.get("lines", [])):
            cle = (bloc["number"], i)
            if ligne["dir"] != (1.0, 0.0) or ligne["bbox"][3] < MARGE_HAUTE:
                exclues.add(cle)
            spans = [s for s in ligne["spans"] if s["text"].strip()]
            if spans and all(s["flags"] & 16 and s["size"] >= TAILLE_TITRE for s in spans):
                taille = spans[0]["size"]
                niveaux[cle] = 1 if taille >= 14 else 2 if taille >= 11.5 else 3
    mots = [w for w in page.get_text("words", flags=TEXT_FLAGS) if (w[5], w[6]) not in exclues]

    blocs: list[tuple[float, Bloc]] = []
    if ocr is not None:
        for image in page.get_image_info():
            cadre = pymupdf.Rect(image["bbox"]) & page.rect
            # Un logo, ou une image sous une couche de texte (déjà lue), n'est pas relu.
            if cadre.width < LARGEUR_IMAGE or cadre.height < HAUTEUR_IMAGE or _dans(mots, cadre):
                continue
            png = page.get_pixmap(clip=cadre, dpi=RESOLUTION_OCR).tobytes("png")
            for k, bloc in enumerate(blocs_ocr(ocr.lire(png))):
                blocs.append((cadre.y0 + k * 1e-3, bloc))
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

    def clore() -> None:
        if paragraphe:
            blocs.append((paragraphe[0]["haut"], "\n".join(_ligne(x) for x in paragraphe)))
            paragraphe.clear()

    for i, ligne in enumerate(lignes):
        niveau = min((niveaux.get(c, 0) for c in ligne["cles"]), default=0)
        if niveau:
            clore()
            dernier = blocs[-1][1] if blocs else None
            avant = lignes[i - 1] if i else None
            if (
                isinstance(dernier, Titre)
                and dernier.niveau == niveau
                and avant is not None
                and ligne["haut"] - avant["bas"]
                <= ECART_PARAGRAPHE * (avant["bas"] - avant["haut"])
                and dernier.texte.endswith(_ligne(avant))
            ):
                # Un titre sur deux lignes qui se suivent : un seul titre.
                blocs[-1] = (blocs[-1][0], Titre(niveau, f"{dernier.texte} {_ligne(ligne)}"))
            else:
                blocs.append((ligne["haut"], Titre(niveau, _ligne(ligne))))
            continue
        if paragraphe:
            avant = lignes[i - 1]
            if ligne["haut"] - avant["bas"] > ECART_PARAGRAPHE * (avant["bas"] - avant["haut"]):
                clore()
        paragraphe.append(ligne)
    clore()
    return [bloc for _, bloc in sorted(blocs, key=lambda b: b[0])]


def _centre(mot: Mot) -> pymupdf.Point:
    return pymupdf.Point((mot[0] + mot[2]) / 2, (mot[1] + mot[3]) / 2)


def _dans(mots: list[Mot], cadre: pymupdf.Rect) -> list[Mot]:
    return [m for m in mots if _centre(m) in cadre]


def _lignes(mots: list[Mot]) -> list[dict]:
    """Lignes visuelles : des mots dont le milieu est à la même hauteur, d'un bloc ou d'un autre."""
    lignes: list[dict] = []
    for x0, y0, _x1, y1, mot, bloc, ligne, *_ in sorted(
        mots, key=lambda w: ((w[1] + w[3]) / 2, w[0])
    ):
        milieu, hauteur = (y0 + y1) / 2, y1 - y0
        if lignes and abs(milieu - lignes[-1]["milieu"]) < hauteur / 2:
            lignes[-1]["mots"].append((x0, mot))
            lignes[-1]["bas"] = max(lignes[-1]["bas"], y1)
            lignes[-1]["cles"].add((bloc, ligne))
        else:
            lignes.append(
                {
                    "milieu": milieu,
                    "haut": y0,
                    "bas": y1,
                    "mots": [(x0, mot)],
                    "cles": {(bloc, ligne)},
                }
            )
    return lignes


def _ligne(ligne: dict) -> str:
    return " ".join(mot for _, mot in sorted(ligne["mots"]))


def _texte(mots: list[Mot]) -> str:
    return " ".join(_ligne(ligne) for ligne in _lignes(mots))
