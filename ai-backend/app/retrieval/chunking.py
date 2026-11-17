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
            text = page.get_text("text", sort=True, flags=TEXT_FLAGS)
            passages.extend(Passage(page_number, chunk) for chunk in chunk_text(text))
    return passages
