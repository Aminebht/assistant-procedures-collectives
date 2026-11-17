"""Mise en page des pièces : HTML vers PDF (PyMuPDF), filigrane, tableaux « scannés »."""

import io
import random
from pathlib import Path

import pymupdf
from PIL import Image, ImageFilter

FILIGRANE = "DOCUMENT FICTIF"

PAGE = pymupdf.paper_rect("a4")
MARGE = 56

CSS = """
* { font-family: sans-serif; }
body { font-size: 10pt; line-height: 1.35; }
h1 { font-size: 15pt; margin: 0 0 6pt 0; }
h2 { font-size: 12pt; margin: 12pt 0 4pt 0; }
h3 { font-size: 10.5pt; margin: 8pt 0 3pt 0; }
p { margin: 0 0 6pt 0; text-align: justify; }
table { border-collapse: collapse; width: 100%; margin: 4pt 0 8pt 0; }
th, td { border: 0.5pt solid #555; padding: 2pt 4pt; font-size: 9pt; }
th { background-color: #e8e8e8; }
td.n { text-align: right; }
.petit { font-size: 8pt; color: #444; }
.entete { font-size: 8.5pt; color: #333; margin-bottom: 10pt; }
"""


def _story_pages(html: str) -> pymupdf.Document:
    """Pagine un fragment HTML en A4 et renvoie le PDF en mémoire."""
    story = pymupdf.Story(html=html, user_css=CSS)
    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    zone = PAGE + (MARGE, MARGE + 14, -MARGE, -MARGE)
    more = True
    while more:
        device = writer.begin_page(PAGE)
        more, _ = story.place(zone)
        story.draw(device)
        writer.end_page()
    writer.close()
    buffer.seek(0)
    return pymupdf.open("pdf", buffer.read())


# Police intégrée à PyMuPDF qui contient le tiret demi-cadratin et les accents.
_POLICE = pymupdf.Font("cjk")


def _filigrane(page: pymupdf.Page, source: str | None) -> None:
    """Bandeau lisible en tête de page et filigrane diagonal pâle."""
    page.insert_font(fontname="F0", fontbuffer=_POLICE.buffer)
    texte = {"fontname": "F0"}
    page.insert_text((MARGE, 34), FILIGRANE, fontsize=8, color=(0.75, 0.1, 0.1), **texte)
    if source:
        page.insert_text(
            (MARGE, PAGE.height - 30), source[:150], fontsize=6.5, color=(0.35, 0.35, 0.35), **texte
        )
    centre = pymupdf.Point(PAGE.width / 2, PAGE.height / 2)
    page.insert_text(
        centre - (210, -20),
        FILIGRANE,
        **texte,
        fontsize=22,
        color=(0.85, 0.2, 0.2),
        fill_opacity=0.13,
        morph=(centre, pymupdf.Matrix(-35)),
    )


def scan_image(html: str, seed: int) -> bytes:
    """Rend un tableau en image façon photocopie : pas de couche texte, léger biais et bruit."""
    doc = _story_pages(html)
    pix = doc[0].get_pixmap(dpi=110, colorspace=pymupdf.csGRAY)
    image = Image.frombytes("L", (pix.width, pix.height), pix.samples)
    rng = random.Random(seed)
    image = image.rotate(rng.uniform(-0.9, 0.9), expand=False, fillcolor=245)
    # Bruit tiré du même générateur que le biais : `Image.effect_noise` a sa propre graine, et
    # deux passes de `make corpus` donnaient des pages scannées différentes.
    pixels = image.size[0] * image.size[1]
    bruit = Image.frombytes(
        "L", image.size, bytes(min(255, max(0, round(rng.gauss(128, 18)))) for _ in range(pixels))
    )
    image = Image.blend(image, bruit, 0.08).filter(ImageFilter.GaussianBlur(0.4))
    out = io.BytesIO()
    image.save(out, format="JPEG", quality=55)
    return out.getvalue()


def ecrire_pdf(
    chemin: Path,
    html: str,
    *,
    source: str | None = None,
    scans: list[tuple[str, bytes]] | None = None,
) -> int:
    """Écrit la pièce et renvoie son nombre de pages.

    `scans` ajoute des pages dont le contenu n'est qu'une image (titre en texte au-dessus).
    """
    doc = _story_pages(html)
    for titre, image in scans or []:
        page = doc.new_page(width=PAGE.width, height=PAGE.height)
        page.insert_font(fontname="F0", fontbuffer=_POLICE.buffer)
        page.insert_text((MARGE, MARGE + 20), titre, fontsize=11, fontname="F0")
        page.insert_image(PAGE + (MARGE - 10, MARGE + 34, -MARGE + 10, -MARGE), stream=image)
    for page in doc:
        _filigrane(page, source)
    doc.subset_fonts()
    doc.set_metadata({"title": chemin.stem, "producer": "Assistant procédures collectives (fictif)"})
    chemin.parent.mkdir(parents=True, exist_ok=True)
    doc.save(chemin, garbage=4, deflate=True, no_new_id=True)
    pages = doc.page_count
    doc.close()
    return pages
