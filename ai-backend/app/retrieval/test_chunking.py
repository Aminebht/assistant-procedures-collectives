from app.retrieval.chunking import chunk_text
from app.retrieval.lexical import sparse_vector, tokenize


def test_short_paragraphs_are_grouped():
    assert chunk_text("Premier.\n\nDeuxième.", max_chars=100) == ["Premier.\nDeuxième."]


def test_chunks_respect_the_size_limit():
    text = "\n\n".join(f"Paragraphe numéro {i} " * 5 for i in range(40))
    chunks = chunk_text(text, max_chars=300, overlap=50)
    assert len(chunks) > 1
    assert all(len(c) <= 300 for c in chunks)


def test_long_paragraph_is_split_with_overlap():
    chunks = chunk_text("x" * 1000, max_chars=400, overlap=100)
    assert [len(c) for c in chunks] == [400, 400, 400, 100]


def test_tokenize_folds_accents_and_drops_stopwords():
    assert tokenize("Le créancier a déclaré la créance") == ["creancier", "declare", "creance"]


def test_sparse_vector_counts_terms():
    indices, values = sparse_vector("loyer loyer bail")
    assert sorted(values) == [1.0, 2.0]
    assert indices == sorted(indices)
