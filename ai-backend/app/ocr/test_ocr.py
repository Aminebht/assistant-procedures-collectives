import pymupdf
import pytest

from app.config import get_settings
from app.ocr import get_ocr
from app.ocr.cache import CachedOcr
from app.retrieval.chunking import NOTE_OCR, Tableau, blocs_ocr, page_blocs, pdf_passages

LECTURE = """```
Échéance | Date | Intérêts | Total
|---|---|---|---|
| 9 | 15/01/2023 | 44 229,29 € | 638 515,88 € |
10 | 15/04/2023 | 41 120,00 € | 635 406,59 €
```
Arrêté au 31/03/2023."""


class OcrFactice:
    name, model = "factice", "v1"

    def __init__(self, texte: str = LECTURE) -> None:
        self.texte = texte
        self.appels = 0

    def lire(self, png: bytes) -> str:
        self.appels += 1
        assert png.startswith(b"\x89PNG")
        return self.texte


def test_the_reading_becomes_a_table_and_a_paragraph_marked_as_ocr():
    tableau, paragraphe = blocs_ocr(LECTURE)
    assert tableau == Tableau(
        "Échéance | Date | Intérêts | Total",
        (
            "9 | 15/01/2023 | 44 229,29 € | 638 515,88 €",
            "10 | 15/04/2023 | 41 120,00 € | 635 406,59 €",
        ),
        note=NOTE_OCR,
    )
    assert paragraphe == f"{NOTE_OCR}\nArrêté au 31/03/2023."


def _piece_scannee(chemin, texte_par_dessus: bool = False):
    image = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 400, 300), False)
    image.clear_with(200)
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((50, 80), "Tableau d'amortissement", fontsize=15)
        page.insert_image(pymupdf.Rect(50, 100, 450, 400), pixmap=image)
        if texte_par_dessus:
            page.insert_text((60, 200), "Texte natif sur l'image", fontsize=10)
        doc.save(chemin)


def test_a_scanned_image_is_read_and_its_table_keeps_its_header(tmp_path):
    chemin = tmp_path / "scan.pdf"
    _piece_scannee(chemin)
    ocr = OcrFactice()
    passages = pdf_passages(str(chemin), ocr)
    assert ocr.appels == 1
    texte = "\n".join(p.text for p in passages)
    assert NOTE_OCR in texte
    assert "Échéance | Date | Intérêts | Total\n9 | 15/01/2023 | 44 229,29 €" in texte


def test_without_ocr_the_image_is_not_read(tmp_path):
    chemin = tmp_path / "scan.pdf"
    _piece_scannee(chemin)
    assert all(NOTE_OCR not in p.text for p in pdf_passages(str(chemin)))


def test_an_image_under_a_text_layer_is_not_read_again(tmp_path):
    chemin = tmp_path / "scan.pdf"
    _piece_scannee(chemin, texte_par_dessus=True)
    ocr = OcrFactice()
    with pymupdf.open(chemin) as doc:
        page_blocs(doc[0], ocr)
    assert ocr.appels == 0


def test_an_image_is_read_only_once(tmp_path):
    ocr = OcrFactice()
    cache = CachedOcr(ocr, tmp_path / "ocr.sqlite")
    png = b"\x89PNG une image"
    assert cache.lire(png) == cache.lire(png) == LECTURE
    assert ocr.appels == 1
    cache.lire(b"\x89PNG une autre image")
    assert ocr.appels == 2


@pytest.fixture
def reglages(monkeypatch):
    get_settings.cache_clear()
    get_ocr.cache_clear()
    yield monkeypatch
    get_settings.cache_clear()
    get_ocr.cache_clear()


def test_ocr_is_off_by_default(reglages):
    reglages.setenv("OCR_PROVIDER", "aucun")
    assert get_ocr() is None


def test_gemini_ocr_needs_a_key(reglages):
    from app.config import ConfigurationError

    reglages.setenv("OCR_PROVIDER", "gemini")
    reglages.setenv("GEMINI_API_KEY", "")
    with pytest.raises(ConfigurationError):
        get_ocr()
