import pymupdf

from app.retrieval.chunking import Tableau, chunk_blocs, chunk_text, page_blocs, page_text
from app.retrieval.lexical import sparse_vector, tokenize


def test_short_paragraphs_are_grouped():
    assert chunk_text("Premier.\n\nDeuxième.", max_chars=100) == ["Premier.\nDeuxième."]


def test_chunks_respect_the_size_limit():
    text = "\n\n".join(f"Paragraphe numéro {i} " * 5 for i in range(40))
    chunks = chunk_text(text, max_chars=300, overlap=50)
    assert len(chunks) > 1
    assert all(len(c) <= 300 for c in chunks)


def test_a_word_longer_than_a_passage_is_sliced_not_lost():
    chunks = chunk_text("x" * 1000, max_chars=400, overlap=100)
    assert [len(c) for c in chunks] == [400, 400, 200]


def test_a_long_paragraph_is_cut_between_sentences():
    phrase = "Le loyer est payable par trimestre et d'avance au bailleur désigné. "
    texte = "3. Loyer\n" + phrase * 12
    chunks = chunk_text(texte, max_chars=300)
    assert all(len(c) <= 300 for c in chunks)
    assert all(c.endswith("désigné.") for c in chunks)
    # Le titre court part avec le début du paragraphe.
    assert chunks[0].startswith("3. Loyer Le loyer")


def test_abbreviations_do_not_end_a_sentence():
    texte = "Selon l'art. L. 622-24 du code, M. Martin déclare. Le délai court. " * 8
    for chunk in chunk_text(texte, max_chars=200):
        assert not chunk.startswith(("L. 622", "622-24", "Martin"))


def test_a_long_sentence_is_cut_between_words_with_overlap():
    texte = " ".join(f"mot{i}" for i in range(200))
    chunks = chunk_text(texte, max_chars=120, overlap=30)
    mots = [set(c.split()) for c in chunks]
    assert all(len(c) <= 120 for c in chunks)
    assert set().union(*mots) == set(texte.split())
    assert all(a & b for a, b in zip(mots, mots[1:], strict=False))


def test_tokenize_folds_accents_and_drops_stopwords():
    assert tokenize("Le créancier a déclaré la créance") == ["creancier", "declare", "creance"]


def test_sparse_vector_counts_terms():
    indices, values = sparse_vector("loyer loyer bail")
    assert sorted(values) == [1.0, 2.0]
    assert indices == sorted(indices)


def test_page_text_drops_the_tilted_watermark_and_the_banner_but_keeps_the_footer(tmp_path):
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((50, 34), "DOCUMENT FICTIF", fontsize=8)
        page.insert_text((50, 100), "3. Les offres reçues", fontsize=12)
        page.insert_text((50, 116), "Sportéa Reprise SAS 1 650 000 euros 64 salariés", fontsize=10)
        page.insert_text((50, 200), "Avis favorable.", fontsize=10)
        page.insert_text((50, 812), "Faits publics : BODACC du 10/08/2022", fontsize=6.5)
        centre = pymupdf.Point(200, 116)
        page.insert_text(
            centre - (60, 0),
            "DOCUMENT FICTIF filigrane",
            fontsize=22,
            morph=(centre, pymupdf.Matrix(-35)),
        )
        texte = page_text(page)

    assert "DOCUMENT" not in texte and "filigrane" not in texte
    assert "1 650 000 euros 64 salariés" in texte
    assert "BODACC du 10/08/2022" in texte
    # Le titre reste avec sa ligne ; un grand écart ouvre un nouveau paragraphe.
    assert "3. Les offres reçues\nSportéa" in texte
    assert "salariés\n\nAvis favorable." in texte


OFFRES = Tableau(
    "Candidat | Prix | Emplois repris",
    (
        "Intersport France | 35 M€ | 1 446 salariés",
        "Frasers Group | 10 M€ | non détaillé",
        "Sportéa Reprise SAS | 1 650 000 € | 64 salariés",
        "Outdoor Dauphiné Partenaires SAS | 780 000 € | 18 salariés",
    ),
)


def test_a_table_that_fits_stays_whole_with_the_text_before_it():
    chunks = chunk_blocs(["3. Les offres reçues", OFFRES], max_chars=700)
    assert chunks == [f"3. Les offres reçues\n{OFFRES.texte()}"]


def test_a_long_table_is_cut_between_rows_under_its_header():
    chunks = chunk_blocs([OFFRES], max_chars=110)
    assert len(chunks) > 1
    assert all(c.startswith("Candidat | Prix | Emplois repris\n") for c in chunks)
    lignes = [ligne for c in chunks for ligne in c.splitlines()[1:]]
    assert lignes == list(OFFRES.lignes)


def test_a_bordered_table_is_read_cell_by_cell(tmp_path):
    chemin = tmp_path / "rapport.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_htmlbox(
            pymupdf.Rect(50, 60, 550, 800),
            "<p>3. Les offres reçues</p>"
            "<table><tr><th>Candidat</th><th>Prix</th></tr>"
            "<tr><td>Outdoor Dauphiné<br>Partenaires SAS</td><td>780 000 euros</td></tr></table>"
            "<p>Avis favorable.</p>",
            css="table { border-collapse: collapse; } th, td { border: 0.5pt solid #555; }",
        )
        doc.save(chemin)
    with pymupdf.open(chemin) as doc:
        blocs = page_blocs(doc[0])

    tableaux = [b for b in blocs if isinstance(b, Tableau)]
    assert tableaux == [
        Tableau("Candidat | Prix", ("Outdoor Dauphiné Partenaires SAS | 780 000 euros",))
    ]
    # Ordre de lecture : le texte d'avant, le tableau, le texte d'après.
    assert [type(b) for b in blocs] == [str, Tableau, str]
