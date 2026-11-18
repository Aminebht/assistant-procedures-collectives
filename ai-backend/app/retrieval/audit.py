"""Audit du découpage des pièces en passages, sans vecteur ni base (`make audit`).

Le découpage décide de ce qu'un passage peut apprendre au LLM : une ligne de tableau séparée de
son en-tête, une phrase coupée ou un passage sans titre se classent mal et se lisent mal. L'audit
lit chaque PDF du corpus, le découpe avec le découpeur de l'indexation et compte, sur toutes les
pièces :

- lignes de tableau coupées (dans aucun passage entières) ou orphelines (sans l'en-tête de leur
  tableau dans le même passage) ;
- coupures au milieu d'une phrase ou d'un mot : un passage qui finit sans ponctuation finale,
  suivi d'un passage de la même pièce qui commence par une minuscule ou un tiret (la fenêtre
  glissante d'un long paragraphe coupe « récapitu|latif ») ;
- passages sans titre : aucun titre de la pièce ni de section dans le passage ;
- passages pollués par le filigrane (« DOCUMENT FICTIF », nombre coupé par des lettres) ;
- mots de la page absents de tous ses passages (texte perdu) ;
- pages qui portent une image dont le texte n'est pas lu : page scannée, sans OCR
  (`OCR_PROVIDER`), ou que l'OCR n'a pas lue.

Il ne coûte aucun appel (avec `OCR_PROVIDER`, une image n'est lue qu'une fois, puis lue dans le
cache) : on peut retoucher le découpage et relancer l'audit jusqu'à ce qu'il soit propre, puis
réindexer une seule fois.

    uv run python -m app.retrieval.audit [--detail]
"""

import argparse
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

from app.config import get_settings
from app.ocr import get_ocr
from app.retrieval.chunking import NOTE_OCR, TEXT_FLAGS, Passage, pdf_passages

FILIGRANE = "DOCUMENT FICTIF"
# Les mots du filigrane, ou un nombre coupé par ses lettres (« 1 650test000 € ») : un mot en
# minuscules entre deux chiffres ; un identifiant d'adresse (« FR001400NLM4 ») n'en est pas un.
_POLLUTION = re.compile(r"\d[a-zà-ÿ]{3,}\d|(?i:document fictif)")
_FIN_DE_PHRASE = re.compile(r"[.!?:;»)…]\s*$")
# Suite d'une phrase ou d'un mot : une minuscule ou un tiret, sauf une adresse qui commence.
_SUITE = re.compile(r"^(?!https?:)[a-zà-ÿ\-]")
_MOT = re.compile(r"[^\W_]+")
# Texte courant en 10 pt ; un titre est en gras et plus grand (h1 15, h2 12, h3 10,5).
_TAILLE_TITRE = 10.4


def mots(texte: str) -> set[str]:
    """Mots et nombres de deux caractères au moins, en minuscules : une lettre isolée vient
    souvent du filigrane diagonal glissé dans une cellule."""
    return {m.lower() for m in _MOT.findall(texte) if len(m) >= 2}


@dataclass(frozen=True)
class Tableau:
    page: int
    entete: list[str]
    lignes: list[list[str]]


@dataclass(frozen=True)
class Page:
    numero: int
    texte: str
    titres: list[str]
    tableaux: list[Tableau]
    image: bool


@dataclass
class Constats:
    lignes: int = 0
    lignes_coupees: list[str] = field(default_factory=list)
    lignes_orphelines: list[str] = field(default_factory=list)
    frontieres: int = 0
    coupures: list[str] = field(default_factory=list)
    passages: int = 0
    sans_titre: list[str] = field(default_factory=list)
    filigrane: list[str] = field(default_factory=list)
    mots_perdus: list[str] = field(default_factory=list)
    pages: int = 0
    pages_image: list[str] = field(default_factory=list)

    def ajouter(self, autre: "Constats") -> None:
        for nom, valeur in vars(autre).items():
            setattr(self, nom, getattr(self, nom) + valeur)


# --- Contrôles, sur des textes : testés sans PDF ---------------------------------------------


def lignes_de_tableau(
    tableau: Tableau, passages: list[str], piece: str
) -> tuple[int, list[str], list[str]]:
    """(lignes, coupées, orphelines) : une ligne est entière si un passage contient tous ses
    mots, et orpheline si ce passage ne contient pas aussi ceux de l'en-tête."""
    entete = mots(" ".join(tableau.entete))
    coupees, orphelines = [], []
    vocabulaires = [mots(p) for p in passages]
    for ligne in tableau.lignes:
        attendus = mots(" ".join(ligne))
        if not attendus:
            continue
        nom = f"{piece}, p. {tableau.page} : {' '.join(ligne[0].split())[:40]}"
        porteurs = [v for v in vocabulaires if attendus <= v]
        if not porteurs:
            coupees.append(nom)
        elif not any(entete <= v for v in porteurs):
            orphelines.append(nom)
    return len(tableau.lignes), coupees, orphelines


def corps(passage: str, titres: list[str]) -> str:
    """Le passage sans sa ligne de contexte (« Titre de la pièce › Section »), si elle y est."""
    premiere, _, reste = passage.partition("\n")
    normes = {" ".join(t.split()) for t in titres}
    if reste and all(" ".join(t.split()) in normes for t in premiere.split(" › ")):
        return reste
    return passage


def coupures(passages: list[str], piece: str, titres: list[str] = ()) -> tuple[int, list[str]]:
    """(frontières, coupures) : entre deux passages d'une même pièce, une frontière qui ne tombe
    pas après une ponctuation finale, et dont le passage suivant reprend en minuscule, coupe une
    phrase ou un mot. Un passage qui finit sur une ligne de tableau (« Total 780 000,00 € »)
    suivie d'un titre n'en est pas une. Le passage suivant est lu sans sa ligne de contexte."""
    passages = [corps(p, list(titres)) for p in passages]
    trouvees = [
        f"{piece}, après le passage {i + 1} : « …{' '.join(a.split()[-4:])} | {b[:20]}… »"
        for i, (a, b) in enumerate(zip(passages, passages[1:], strict=False))
        if not _FIN_DE_PHRASE.search(a) and _SUITE.match(b)
    ]
    return max(len(passages) - 1, 0), trouvees


def sans_titre(passages: list[str], titres: list[str], piece: str) -> list[str]:
    """Passages qui ne contiennent ni le titre de la pièce ni un titre de section."""
    normes = [" ".join(t.split()).lower() for t in titres if t.strip()]
    return [
        f"{piece}, passage {i + 1}"
        for i, p in enumerate(passages)
        if not any(t in " ".join(p.split()).lower() for t in normes)
    ]


def filigrane(passages: list[str], piece: str) -> list[str]:
    return [
        f"{piece}, passage {i + 1} : « {m[0]} »"
        for i, p in enumerate(passages)
        if (m := _POLLUTION.search(p))
    ]


def mots_perdus(page: Page, passages: list[str], piece: str) -> list[str]:
    """Mots de la page (hors filigrane) absents de tous ses passages."""
    perdus = mots(page.texte) - mots(FILIGRANE) - set().union(*map(mots, passages))
    return [f"{piece}, p. {page.numero} : {m}" for m in sorted(perdus)]


# --- Lecture des PDF ---------------------------------------------------------------------------


def _lignes(page: pymupdf.Page) -> Iterable[tuple[float, bool, str]]:
    """(taille, gras, texte) de chaque ligne horizontale, sans le filigrane."""
    for bloc in page.get_text("dict", flags=TEXT_FLAGS)["blocks"]:
        for ligne in bloc.get("lines", []):
            texte = "".join(s["text"] for s in ligne["spans"]).strip()
            if not texte or ligne["dir"] != (1.0, 0.0) or texte == FILIGRANE:
                continue
            span = ligne["spans"][0]
            yield span["size"], bool(span["flags"] & 16), texte


def lire_page(page: pymupdf.Page) -> Page:
    lignes = list(_lignes(page))
    titres = [t for taille, gras, t in lignes if gras and taille >= _TAILLE_TITRE]
    tableaux = []
    for t in page.find_tables().tables:
        cellules = [[" ".join((c or "").split()) for c in r] for r in t.extract()]
        if len(cellules) > 1:
            tableaux.append(Tableau(page.number + 1, cellules[0], cellules[1:]))
    return Page(
        numero=page.number + 1,
        texte="\n".join(t for _, _, t in lignes),
        titres=titres,
        tableaux=tableaux,
        image=bool(page.get_images()),
    )


def auditer(
    chemin: Path, piece: str, decouper: Callable[[str], list[Passage]] = pdf_passages
) -> Constats:
    with pymupdf.open(chemin) as doc:
        pages = [lire_page(p) for p in doc]
    passages = decouper(str(chemin))
    textes = [p.text for p in passages]
    titres = [t for p in pages for t in p.titres]
    c = Constats(passages=len(passages), pages=len(pages))
    for page in pages:
        de_la_page = [p.text for p in passages if p.page == page.numero]
        for tableau in page.tableaux:
            n, coupees, orphelines = lignes_de_tableau(tableau, de_la_page, piece)
            c.lignes += n
            c.lignes_coupees += coupees
            c.lignes_orphelines += orphelines
        c.mots_perdus += mots_perdus(page, de_la_page, piece)
        if page.image and not any(NOTE_OCR in t for t in de_la_page):
            c.pages_image.append(f"{piece}, p. {page.numero}")
    c.frontieres, c.coupures = coupures(textes, piece, titres)
    c.sans_titre = sans_titre(textes, titres, piece)
    c.filigrane = filigrane(textes, piece)
    return c


def rapport(c: Constats, detail: bool) -> str:
    controles = [
        ("Lignes de tableau coupées", c.lignes_coupees, f"{c.lignes} lignes"),
        ("Lignes de tableau sans leur en-tête", c.lignes_orphelines, f"{c.lignes} lignes"),
        ("Coupures dans une phrase ou un mot", c.coupures, f"{c.frontieres} frontières"),
        ("Passages sans titre de pièce ni de section", c.sans_titre, f"{c.passages} passages"),
        ("Passages pollués par le filigrane", c.filigrane, f"{c.passages} passages"),
        ("Mots perdus", c.mots_perdus, f"{c.pages} pages"),
        ("Pages avec une image non lue", c.pages_image, f"{c.pages} pages"),
    ]
    lignes = [
        "| Contrôle | Trouvés | Sur |",
        "|---|---|---|",
        *(f"| {nom} | {len(trouves)} | {sur} |" for nom, trouves, sur in controles),
    ]
    if detail:
        for titre, trouves in [
            ("Lignes coupées", c.lignes_coupees),
            ("Lignes sans en-tête", c.lignes_orphelines),
            ("Coupures", c.coupures),
            ("Filigrane", c.filigrane),
            ("Mots perdus", c.mots_perdus),
            ("Pages avec une image non lue", c.pages_image),
        ]:
            if trouves:
                lignes += ["", f"## {titre}", "", *(f"- {t}" for t in trouves)]
    return "\n".join(lignes)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--detail", action="store_true", help="liste chaque constat")
    args = parser.parse_args()
    racine = get_settings().corpus_dir
    # Avec OCR_PROVIDER, les images sont lues comme à l'indexation (cache : une seule fois).
    ocr = get_ocr()

    def decouper(chemin: str) -> list[Passage]:
        return pdf_passages(chemin, ocr)

    total = Constats()
    for chemin in sorted(racine.rglob("*.pdf")):
        total.ajouter(auditer(chemin, str(chemin.relative_to(racine)), decouper))
    print(rapport(total, args.detail))


if __name__ == "__main__":
    main()
