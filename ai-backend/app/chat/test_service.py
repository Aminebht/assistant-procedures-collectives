from datetime import date

from app.chat import service
from app.chat.prompt import build_prompt
from app.chat.schemas import AnswerRequest
from app.chat.service import (
    ABSTENTION_PORTEFEUILLE,
    answer_question,
    group_sources,
    repartir,
)
from app.llm.stub import StubProvider
from app.retrieval.search import Hit, QueryVector, scope_filter
from app.tools.data import Dossier


def hit(doc: str, page: int, score: float = 0.5, text: str = "texte") -> Hit:
    return Hit(score, doc, f"{doc}.pdf", "bail", page, text)


def test_sources_group_pages_by_document_in_rank_order():
    sources = group_sources([hit("b", 3), hit("a", 1), hit("b", 1)])
    assert [(s.document_id, s.pages) for s in sources] == [("b", [1, 3]), ("a", [1])]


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
    keys = [c.key for c in scope_filter("etude", ["d1", "d2"]).must]
    assert keys == ["etude_id", "dossier_id"]


def test_an_empty_dossier_list_finds_nothing_rather_than_the_whole_etude():
    [_, dossiers] = scope_filter("etude", []).must
    assert dossiers.match.any == []


def test_extracts_are_labelled_with_their_dossier():
    extrait = Hit(0.5, "d", "Bail.pdf", "bail", 2, "Loyer 10 000 €.", dossier_id="g")
    prompt = build_prompt("Question ?", [extrait], {"g": "Go Sport"})
    assert "[Extrait 1 — dossier Go Sport — Bail.pdf, p. 2]" in prompt
    assert "[Extrait 1 — Bail.pdf, p. 2]" in build_prompt("Question ?", [extrait])
    assert "Loyer 10 000 €." in StubProvider().complete("", prompt)


class PromptLLM:
    name = "invite"

    def __init__(self):
        self.prompt = ""

    def complete(self, system: str, prompt: str) -> str:
        self.prompt = prompt
        return "réponse"


def test_absent_words_are_given_to_the_llm_as_evidence(monkeypatch):
    fake_routing(monkeypatch, scores={"c": 0.41, "g": 0.31})
    llm = PromptLLM()
    answer_question(AnswerRequest(question="Passif de Pimkie ?", etude_id="a"), llm, None)
    assert "absents de toutes les pièces des dossiers consultés : pimkie\n" in llm.prompt


def test_the_prompt_lists_the_dossiers_of_the_extracts_once():
    extraits = [
        Hit(0.6, "d1", "A.pdf", "bail", 1, "a", dossier_id="g"),
        Hit(0.5, "d2", "B.pdf", "bail", 1, "b", dossier_id="c"),
        Hit(0.4, "d3", "C.pdf", "bail", 1, "c", dossier_id="g"),
    ]
    prompt = build_prompt("Question ?", extraits, {"g": "Go Sport", "c": "Camaïeu"})
    assert "Dossiers des extraits : Go Sport, Camaïeu\n" in prompt
    assert "Dossiers des extraits" not in build_prompt("Question ?", extraits)


def test_the_passage_budget_is_shared_between_dossiers():
    assert repartir(8, 1) == [8]
    assert repartir(8, 2) == [4, 4]
    assert repartir(8, 3) == [3, 3, 2]


def test_portfolio_abstention_is_recognised_by_the_eval():
    # Même motif que eval/scoring.py : une abstention doit dire « ne trouve pas ».
    assert "ne trouve pas" in ABSTENTION_PORTEFEUILLE


class NoLLM:
    name = "aucun"

    def complete(self, system: str, prompt: str) -> str:
        raise AssertionError("le LLM ne doit pas être appelé")


class EchoLLM:
    name = "echo"

    def complete(self, system: str, prompt: str) -> str:
        return "réponse"


def fake_routing(monkeypatch, *, scores, using="dense-voyage-voyage-4-lite"):
    """Remplace Postgres, l'embedder et Qdrant ; renvoie les appels de recherche observés."""

    def dossier(id_, nom):
        return Dossier(
            id=id_, nom=nom, debiteur=nom, siren=None, procedure="sauvegarde",
            tribunal="TC", date_ouverture=date(2023, 1, 1), date_publication_bodacc=None,
            numero_repertoire="1",
        )  # fmt: skip

    calls = {"vote": 0, "search": []}

    def vote(query, *, etude_id, dossiers, limit):
        calls["vote"] += 1
        return scores

    def search(query, *, etude_id, dossiers, limit):
        calls["search"].append((dossiers, limit))
        return [hit("doc", 1, 0.6)]

    monkeypatch.setattr(
        service, "list_dossiers", lambda e: [dossier("c", "Camaïeu"), dossier("g", "Go Sport")]
    )
    monkeypatch.setattr(service, "query_vector", lambda q, e: QueryVector(using, [0.0]))
    monkeypatch.setattr(service, "best_score_by_dossier", vote)
    monkeypatch.setattr(service, "search_vector", search)
    monkeypatch.setattr(service, "termes_absents", lambda q, *, etude_id, dossiers: ["pimkie"])
    return calls


def test_no_dossier_close_enough_abstains_without_calling_the_llm(monkeypatch):
    fake_routing(monkeypatch, scores={"c": 0.34, "g": 0.26})
    response = answer_question(
        AnswerRequest(question="Passif d'Orpea ?", etude_id="a"), NoLLM(), None
    )
    assert response.answer == ABSTENTION_PORTEFEUILLE
    assert response.confidence is None
    assert response.sources == []


def test_a_question_asked_in_a_dossier_never_runs_the_vote(monkeypatch):
    calls = fake_routing(monkeypatch, scores={})
    answer_question(
        AnswerRequest(question="Passif ?", etude_id="a", dossier_id="c"), EchoLLM(), None
    )
    assert calls["vote"] == 0
    assert calls["search"] == [("c", 8)]


def test_a_named_dossier_skips_the_vote(monkeypatch):
    calls = fake_routing(monkeypatch, scores={})
    answer_question(AnswerRequest(question="Les baux de camaieu ?", etude_id="a"), EchoLLM(), None)
    assert calls["vote"] == 0
    assert calls["search"] == [("c", 8)]


def test_a_calibrated_tie_shares_the_budget_between_dossiers(monkeypatch):
    calls = fake_routing(monkeypatch, scores={"g": 0.627, "c": 0.619})
    answer_question(AnswerRequest(question="Créance URSSAF ?", etude_id="a"), EchoLLM(), None)
    assert calls["search"] == [("g", 4), ("c", 4)]


def test_without_calibrated_thresholds_one_search_covers_the_kept_dossiers(monkeypatch):
    calls = fake_routing(monkeypatch, scores={"g": 9.0, "c": 3.0}, using="lexical")
    answer_question(AnswerRequest(question="Créance URSSAF ?", etude_id="a"), EchoLLM(), None)
    assert calls["search"] == [(["g", "c"], 8)]
