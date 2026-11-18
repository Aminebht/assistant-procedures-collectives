from datetime import date
from decimal import Decimal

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
from app.tools.registry import Tool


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


def test_the_executor_injects_the_etude_and_checks_the_dossier(monkeypatch):
    vus = []
    outil = service.TOOLS["lister_baux"]
    faux = Tool(outil.name, outil.description, outil.parameters,
                lambda e, d: vus.append((e, d)) or [hit("bail", 1)])  # fmt: skip
    monkeypatch.setitem(service.TOOLS, "lister_baux", faux)
    hits = [hit("p1", 1), hit("p2", 1)]
    executer = service.Executeur(
        "etude-a", ["c"], {"c": "Camaïeu"}, hits, [{"name": "lister_baux"}]
    )

    assert executer("lister_prets", {"dossier": "Camaïeu"}).startswith("Erreur")
    assert executer("lister_baux", {"dossier": "Orpea"}).startswith("Erreur : dossier inconnu")
    assert executer("lister_baux", None).startswith("Erreur")
    resultat = executer("lister_baux", {"dossier": "Camaïeu"})
    assert resultat.startswith("[Extrait 3 — ")  # à la suite des deux passages
    assert vus == [("etude-a", "c")]  # étude imposée par le code, dossier ramené à son id
    assert len(hits) == 3
    assert executer("lister_baux", {"dossier": "Camaïeu"}) == resultat  # pas de second appel
    assert vus == [("etude-a", "c")]


def test_a_provider_without_tool_calling_never_queries_the_tools(monkeypatch):
    fake_routing(monkeypatch, scores={"c": 0.6})
    monkeypatch.setattr(
        service, "count_structured", lambda *a: (_ for _ in ()).throw(AssertionError)
    )
    answer_question(AnswerRequest(question="Baux ?", etude_id="a", dossier_id="c"), EchoLLM(), None)


class ToolLLM:
    name = "outils"

    def __init__(self, choix):
        self.choix = choix
        self.prompt = ""

    def choose_tools(self, system, prompt, tools):
        self.menu = [t["name"] for t in tools]
        return self.choix

    def complete(self, system, prompt):
        self.prompt = prompt
        return "Total 720 300,00 € (Extrait 2)."


def test_chosen_tools_run_and_their_extracts_reach_the_answer(monkeypatch):
    fake_routing(monkeypatch, scores={"c": 0.6})
    monkeypatch.setattr(
        service, "count_structured", lambda e, d: {"baux": 6, "prets": 0, "creances": 0}
    )
    outil = service.TOOLS["lister_baux"]
    total = Hit(
        1.0, "d3", "bail-3.pdf", "donnees_structurees", 1, "Total 720 300,00 €", dossier_id="c"
    )
    faux = Tool(outil.name, outil.description, outil.parameters, lambda e, d: [total])
    monkeypatch.setitem(service.TOOLS, "lister_baux", faux)
    llm = ToolLLM([("lister_baux", {"dossier": "Camaïeu"})])
    reponse = answer_question(
        AnswerRequest(question="Total des loyers ?", etude_id="a", dossier_id="c"), llm, None
    )
    assert llm.menu == ["lister_baux"]  # pas d'outil de prêts ni de créances : aucune donnée
    assert "[Extrait 2 — dossier Camaïeu — données structurées" in llm.prompt
    assert [s.document_id for s in reponse.sources] == ["d3"]
    assert reponse.confidence == 1.0


def test_the_prompt_gives_the_sheet_of_the_consulted_dossiers():
    camaieu = Dossier(
        id="c", nom="Camaïeu", debiteur="ACIAM (enseigne Camaïeu)", siren=None,
        procedure="liquidation_judiciaire", tribunal="Tribunal de commerce de Lille Métropole",
        date_ouverture=date(2022, 8, 1), date_publication_bodacc=date(2022, 8, 10),
        numero_repertoire="2022-LJ-0412",
    )  # fmt: skip
    prompt = build_prompt("Quel tribunal ?", [], {"c": "Camaïeu"}, None, [camaieu])
    assert "Fiche des dossiers consultés (plateforme, pas une pièce) :" in prompt
    assert (
        "- Camaïeu : débiteur ACIAM (enseigne Camaïeu) ; procédure : liquidation judiciaire ; "
        "Tribunal de commerce de Lille Métropole ; ouverture le 01/08/2022 ; publication au "
        "BODACC le 10/08/2022 ; répertoire n° 2022-LJ-0412"
    ) in prompt


class FicheLLM:
    name = "fiche"

    def complete(self, system, prompt):
        self.prompt = prompt
        return "Tribunal de commerce de Lille Métropole (fiche du dossier)."


def test_an_answer_from_the_sheet_has_no_piece_as_source(monkeypatch):
    fake_routing(monkeypatch, scores={"c": 0.6})
    llm = FicheLLM()
    reponse = answer_question(
        AnswerRequest(question="Quel tribunal ?", etude_id="a", dossier_id="c"), llm, None
    )
    assert "Fiche des dossiers consultés" in llm.prompt
    assert reponse.sources == []
    assert reponse.confidence is None


class PortefeuilleLLM:
    """Analyseur qui choisit des outils donnés ; rédacteur qui note l'invite."""

    name = "portefeuille"

    def __init__(self, choix):
        self.choix = choix
        self.menu: list[str] = []
        self.prompt = ""

    def choose_tools(self, system, prompt, tools):
        self.menu = [t["name"] for t in tools]
        return self.choix

    def complete(self, system, prompt):
        self.prompt = prompt
        return "URSSAF : 742 118,60 € (Extrait 1)."


def portfolio_tool(monkeypatch, nom, extraits):
    outil = service.TOOLS[nom]
    faux = Tool(outil.name, outil.description, outil.parameters, lambda e, **f: extraits)
    monkeypatch.setitem(service.TOOLS, nom, faux)


URSSAF = Hit(
    1.0, "u3", "urssaf.pdf", "donnees_structurees", 1, "URSSAF 742 118,60 €", dossier_id="g"
)


def test_a_portfolio_tool_answers_even_when_no_dossier_passes_the_floor(monkeypatch):
    calls = fake_routing(monkeypatch, scores={"c": 0.30, "g": 0.25})
    portfolio_tool(monkeypatch, "creances_du_portefeuille", [URSSAF])
    llm = PortefeuilleLLM([("creances_du_portefeuille", {"creancier": "URSSAF"})])
    reponse = answer_question(
        AnswerRequest(question="Créances URSSAF de mes dossiers ?", etude_id="a"), llm, None
    )
    assert "creances_du_portefeuille" in llm.menu
    assert calls["search"] == []  # pas de passages de quelques dossiers
    assert "[Extrait 1 — dossier Go Sport — données structurées" in llm.prompt
    assert [s.document_id for s in reponse.sources] == ["u3"]


def test_without_portfolio_tool_and_without_dossier_the_answer_is_the_fixed_abstention(monkeypatch):
    fake_routing(monkeypatch, scores={"c": 0.30, "g": 0.25})
    llm = PortefeuilleLLM([])
    reponse = answer_question(AnswerRequest(question="Passif de Pimkie ?", etude_id="a"), llm, None)
    assert reponse.answer == ABSTENTION_PORTEFEUILLE
    assert llm.prompt == ""  # le rédacteur n'est pas appelé


def test_an_empty_portfolio_tool_falls_back_to_the_retained_dossiers(monkeypatch):
    calls = fake_routing(monkeypatch, scores={"g": 0.6, "c": 0.3})
    portfolio_tool(monkeypatch, "creances_du_portefeuille", [])
    llm = PortefeuilleLLM([("creances_du_portefeuille", {"creancier": "inconnu"})])
    answer_question(AnswerRequest(question="Créances de X ?", etude_id="a"), llm, None)
    assert calls["search"] == [("g", 8)]  # repli : les passages du dossier retenu


def test_a_question_asked_in_a_dossier_is_never_offered_portfolio_tools(monkeypatch):
    fake_routing(monkeypatch, scores={})
    monkeypatch.setattr(
        service, "count_structured", lambda e, d: {"baux": 6, "prets": 0, "creances": 0}
    )
    llm = PortefeuilleLLM([])
    answer_question(AnswerRequest(question="Baux ?", etude_id="a", dossier_id="c"), llm, None)
    assert llm.menu == ["lister_baux"]


def test_portfolio_filters_are_checked_against_the_schema():
    assert service.filtres(
        "creances_du_portefeuille", {"nature": "privilegiee", "montant_min": 1000}
    ) == {
        "nature": "privilegiee",
        "montant_min": Decimal("1000"),
    }
    assert service.filtres("creances_du_portefeuille", {"nature": "inventee"}).startswith("Erreur")
    assert service.filtres("creances_du_portefeuille", {"montant_min": "beaucoup"}).startswith(
        "Erreur"
    )
    assert service.filtres("pieces_manquantes", {}).startswith("Erreur : paramètre requis")
    # null pour un filtre facultatif : sans filtre, et le schéma l'autorise (sinon Groq refuse).
    assert service.filtres("creances_du_portefeuille", {"creancier": None, "nature": None}) == {}
    schema = service.metier.PORTEFEUILLE["creances_du_portefeuille"]["properties"]
    assert schema["creancier"]["type"] == ["string", "null"]
    assert None in schema["nature"]["enum"]


class AnalyseEnPanne(PortefeuilleLLM):
    def choose_tools(self, system, prompt, tools):
        from app.ratelimit import QuotaExhausted

        raise QuotaExhausted("Groq : quota du fournisseur atteint")


def test_a_failing_scope_analysis_never_blocks_the_answer(monkeypatch):
    fake_routing(monkeypatch, scores={"c": 0.30, "g": 0.25})
    llm = AnalyseEnPanne([])
    reponse = answer_question(AnswerRequest(question="Passif d'Orpea ?", etude_id="a"), llm, None)
    assert reponse.answer == ABSTENTION_PORTEFEUILLE  # comme avant l'analyse : sans LLM
