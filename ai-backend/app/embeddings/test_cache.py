from app.embeddings.cache import CachedEmbedder


class CountingEmbedder:
    def __init__(self, name="voyage", model="voyage-4-lite", dim=4):
        self.name, self.model, self.dim = name, model, dim
        self.calls: list[tuple[list[str], str]] = []

    def embed(self, texts, input_type):
        self.calls.append((list(texts), input_type))
        return [[float(len(t)), float(self.dim)] for t in texts]


def test_a_question_already_seen_costs_no_call_even_after_a_restart(tmp_path):
    path = tmp_path / "cache.sqlite"
    inner = CountingEmbedder()
    first = CachedEmbedder(inner, path).embed(["loyer du lot 12", "total"], input_type="query")

    # Un nouveau processus (make eval relancé) relit le même fichier.
    again = CachedEmbedder(inner, path)
    assert again.embed(["total", "loyer du lot 12"], input_type="query") == first[::-1]
    assert again.embed(["autre", "total"], input_type="query")[1] == first[1]
    assert inner.calls == [(["loyer du lot 12", "total"], "query"), (["autre"], "query")]


def test_another_model_or_dimension_never_reads_an_old_vector(tmp_path):
    path = tmp_path / "cache.sqlite"
    CachedEmbedder(CountingEmbedder(), path).embed(["q"], input_type="query")
    for other in (CountingEmbedder(model="voyage-4"), CountingEmbedder(dim=8)):
        CachedEmbedder(other, path).embed(["q"], input_type="query")
        assert len(other.calls) == 1


def test_documents_are_not_cached(tmp_path):
    inner = CountingEmbedder()
    cached = CachedEmbedder(inner, tmp_path / "cache.sqlite")
    cached.embed(["page"], input_type="document")
    cached.embed(["page"], input_type="document")
    assert len(inner.calls) == 2
