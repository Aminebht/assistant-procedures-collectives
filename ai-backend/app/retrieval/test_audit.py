import pymupdf

from app.retrieval.audit import (
    Tableau,
    auditer,
    coupures,
    filigrane,
    lignes_de_tableau,
    sans_titre,
)
from app.retrieval.chunking import Passage

OFFRES = Tableau(
    page=1,
    entete=["Candidat", "Prix"],
    lignes=[["Intersport France", "35 M€"], ["Outdoor Dauphiné", "780 000 €"]],
)


def test_a_table_row_with_its_header_is_whole():
    passages = ["Candidat Prix Intersport France 35 M€ Outdoor Dauphiné 780 000 €"]
    assert lignes_de_tableau(OFFRES, passages, "rapport") == (2, [], [])


def test_a_table_row_without_its_header_is_an_orphan():
    passages = ["Candidat Prix Intersport France 35 M€", "Outdoor Dauphiné 780 000 €"]
    _, coupees, orphelines = lignes_de_tableau(OFFRES, passages, "rapport")
    assert coupees == []
    assert orphelines == ["rapport, p. 1 : Outdoor Dauphiné"]


def test_a_table_row_split_between_passages_is_cut():
    passages = ["Candidat Prix Outdoor", "Dauphiné 780 000 €"]
    _, coupees, _ = lignes_de_tableau(OFFRES, passages, "rapport")
    assert "rapport, p. 1 : Outdoor Dauphiné" in coupees


def test_a_cut_inside_a_word_is_found_but_not_a_table_end():
    passages = [
        "Les charges selon l'état récapitu",
        "latif annexé.",
        "Total 780 000,00 €",
        "4. Emplois",
    ]
    frontieres, trouvees = coupures(passages, "bail")
    assert frontieres == 3
    assert len(trouvees) == 1 and "récapitu" in trouvees[0]


def test_a_cut_is_judged_after_the_context_line():
    passages = [
        "Bail › Article 9 — Clause résolutoire\nsous réserve des dispositions d'ordre public",
        "Bail › Article 9 — Clause résolutoire\napplicables en cas de procédure collective.",
    ]
    titres = ["Bail", "Article 9 — Clause résolutoire"]
    assert len(coupures(passages, "bail", titres)[1]) == 1
    assert coupures(passages, "bail")[1] == []


def test_a_passage_with_a_title_has_context():
    passages = ["3. Les offres reçues Candidat Prix", "Outdoor Dauphiné 780 000 €"]
    assert sans_titre(passages, ["3. Les offres reçues"], "rapport") == ["rapport, passage 2"]


def test_watermark_words_and_broken_numbers_are_found():
    passages = [
        "Prix 1 650test000 €",
        "DOCUMENT FICTIF Bail",
        "Prix 1 650 000 €",
        "https://www.zonebourse.com/emeis-FR001400NLM4/",
    ]
    assert len(filigrane(passages, "rapport")) == 2


def test_a_pdf_is_read_with_its_titles_and_tables(tmp_path):
    chemin = tmp_path / "rapport.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_htmlbox(
            pymupdf.Rect(50, 50, 550, 800),
            "<h2 style='font-size:12pt'>3. Les offres reçues</h2>"
            "<table border='1'><tr><th>Candidat</th><th>Prix</th></tr>"
            "<tr><td>Intersport France</td><td>35 M€</td></tr>"
            "<tr><td>Outdoor Dauphiné</td><td>780 000 €</td></tr></table>",
            css="table { border-collapse: collapse; } th, td { border: 0.5pt solid #555; }",
        )
        doc.save(chemin)

    def decouper(_: str) -> list[Passage]:
        return [
            Passage(1, "3. Les offres reçues Candidat Prix Intersport France 35 M€"),
            Passage(1, "Outdoor Dauphiné 780 000 €"),
        ]

    constats = auditer(chemin, "rapport", decouper)
    assert constats.lignes == 2
    assert constats.lignes_orphelines == ["rapport, p. 1 : Outdoor Dauphiné"]
    assert constats.sans_titre == ["rapport, passage 2"]
