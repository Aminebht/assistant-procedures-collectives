import json

from app.chat import service
from app.chat.schemas import AnswerRequest
from app.chat.service import answer_question
from app.chat.test_service import fake_routing
from app.chat.verificateur import verifier
from app.ratelimit import QuotaExhausted
from app.retrieval.search import Hit

INITIALE = Hit(
    0.6, "doc-initiale", "offre-initiale.pdf", "offre", 1, "Reprise de 41 salariés sur 52."
)
AMELIOREE = Hit(0.6, "doc-amelioree", "offre-amelioree.pdf", "offre", 1, "Reprise de 64 salariés.")
RENVOIS = {"doc-initiale": 1, "doc-amelioree": 2}


class Verificateur:
    """Renvoie une lecture préparée, et garde l'invite reçue."""

    name = "faux"

    def __init__(self, lecture: str | Exception) -> None:
        self.lecture = lecture
        self.invite = ""

    def complete(self, system: str, prompt: str) -> str:
        self.invite = prompt
        if isinstance(self.lecture, Exception):
            raise self.lecture
        return self.lecture


def lecture(*affirmations: tuple[str, list[int], str]) -> str:
    return json.dumps(
        {"affirmations": [{"texte": t, "renvois": r, "verdict": v} for t, r, v in affirmations]}
    )


def test_the_index_is_the_share_of_confirmed_claims():
    llm = Verificateur(
        "```json\n"
        + lecture(
            ("L'offre initiale reprend 41 salariés", [1], "confirmee"),
            ("L'offre initiale reprend 64 salariés", [1], "contredite"),
        )
        + "\n```"
    )
    v = verifier(llm, "modele", "Réponse [1][2]", [INITIALE, AMELIOREE], RENVOIS)
    assert (v.appuyees, v.total, v.modele) == (1, 2, "modele")
    assert [a.verdict for a in v.affirmations] == ["confirmee", "contredite"]


def test_the_verifier_reads_only_the_cited_extracts_under_their_reference_number():
    llm = Verificateur(lecture(("41 salariés", [1], "confirmee")))
    verifier(llm, "m", "Réponse [1]", [INITIALE], RENVOIS)
    assert "[1] Extrait :\nReprise de 41 salariés sur 52." in llm.invite
    assert "64" not in llm.invite


def test_a_confirmed_claim_with_a_missing_amount_is_downgraded_by_the_code():
    hit = Hit(0.6, "doc", "offre.pdf", "offre", 1, "Prix total : 1 200 000,00 €.")
    llm = Verificateur(lecture(("Prix de 1 650 000 €", [1], "confirmee")))
    v = verifier(llm, "m", "Prix [1]", [hit], {"doc": 1})
    assert v.affirmations[0].verdict == "non_trouvee"
    assert v.appuyees == 0


def test_an_invented_reference_number_is_dropped():
    llm = Verificateur(lecture(("41 salariés", [1, 7], "confirmee")))
    v = verifier(llm, "m", "Réponse [1]", [INITIALE], RENVOIS)
    assert v.affirmations[0].renvois == [1]


def test_an_unreadable_or_failed_verification_gives_nothing():
    assert verifier(Verificateur("pas du JSON"), "m", "R [1]", [INITIALE], RENVOIS) is None
    assert verifier(Verificateur('{"autre": 1}'), "m", "R [1]", [INITIALE], RENVOIS) is None
    quota = Verificateur(QuotaExhausted("quota"))
    assert verifier(quota, "m", "R [1]", [INITIALE], RENVOIS) is None


class CiteLLM:
    name = "cite"

    def complete(self, system: str, prompt: str) -> str:
        return "Le prix est de 1 200 000 € (Extrait 1)."


def _repondre(monkeypatch, verificateur):
    fake_routing(monkeypatch, scores={})
    piece = Hit(0.6, "doc", "offre.pdf", "offre", 1, "Prix total : 1 200 000,00 €.", "c")
    monkeypatch.setattr(service, "search_vector", lambda *a, **k: [piece])
    request = AnswerRequest(question="Prix ?", etude_id="a", dossier_id="c")
    return answer_question(request, CiteLLM(), None, verificateur)


def test_with_the_verifier_the_answer_carries_its_claims(monkeypatch):
    llm = Verificateur(
        lecture(("Prix de 1 200 000 €", [1], "confirmee"), ("Offre retenue", [1], "non_trouvee"))
    )
    response = _repondre(monkeypatch, (llm, "gemini-test"))
    assert response.confidence == 0.5
    assert response.verification.total == 2


def test_a_failed_verification_keeps_the_figure_index(monkeypatch):
    response = _repondre(monkeypatch, (Verificateur(QuotaExhausted("quota")), "gemini-test"))
    assert response.verification is None
    assert response.confidence == 1.0


def test_without_the_verifier_nothing_changes(monkeypatch):
    response = _repondre(monkeypatch, None)
    assert response.verification is None
    assert response.confidence == 1.0
