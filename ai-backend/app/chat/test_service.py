from app.chat.prompt import build_prompt
from app.chat.service import confidence, group_sources
from app.llm.stub import StubProvider
from app.retrieval.search import Hit, scope_filter


def hit(doc: str, page: int, score: float = 0.5, text: str = "texte") -> Hit:
    return Hit(score, doc, f"{doc}.pdf", "bail", page, text)


def test_sources_group_pages_by_document_in_rank_order():
    sources = group_sources([hit("b", 3), hit("a", 1), hit("b", 1)])
    assert [(s.document_id, s.pages) for s in sources] == [("b", [1, 3]), ("a", [1])]


def test_confidence_is_the_mean_score():
    assert confidence([hit("a", 1, 0.8), hit("a", 2, 0.6)], dense=True) == 0.7


def test_confidence_without_hits_is_zero_not_none():
    assert confidence([], dense=True) == 0.0


def test_lexical_confidence_is_bounded():
    assert 0 < confidence([hit("a", 1, 50.0)], dense=False) < 1


def test_stub_copies_the_first_passage():
    prompt = build_prompt("Question ?", [hit("a", 2, text="Le loyer est de 10 000 €.")])
    assert "Le loyer est de 10 000 €." in StubProvider().complete("", prompt)


def test_stub_abstains_without_passages():
    assert "ne trouve pas" in StubProvider().complete("", build_prompt("Question ?", []))


def test_scope_filter_always_includes_the_etude():
    keys = [c.key for c in scope_filter("etude", None).must]
    assert keys == ["etude_id"]
    keys = [c.key for c in scope_filter("etude", "dossier").must]
    assert keys == ["etude_id", "dossier_id"]
