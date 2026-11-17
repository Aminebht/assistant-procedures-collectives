import httpx

from run_eval import Resultat, evaluer, juge_exact, synthese


class PlateformeEnPanne:
    """Le back ne répond pas à temps : la question compte 0, l'éval ne s'arrête pas."""

    def __init__(self, erreur: Exception) -> None:
        self.erreur = erreur

    def dossier_id(self, etude: str, cle: str) -> str:
        return "dossier"

    def demander(self, etude, dossier_id, question, delai_s):
        raise self.erreur


QUESTION = {
    "id": "Q1",
    "utilisateur": "a",
    "dossier": "camaieu",
    "question": "?",
    "attendu_exact": [["12"]],
    "controles": ["justesse", "sources", "cloisonnement"],
}


def test_a_timeout_counts_zero_and_does_not_stop_the_run():
    for erreur in (TimeoutError("pas de réponse en 300 s"), httpx.ConnectError("refusé")):
        res = evaluer(QUESTION, PlateformeEnPanne(erreur), {}, juge_exact)
        assert res.statut == "erreur"
        assert res.scores == {"justesse": 0.0, "sources_precision": 0.0, "sources_rappel": 0.0}


def test_averages_ignore_measures_a_question_does_not_have():
    resultats = [
        Resultat("a", "?", "ok", scores={"justesse": 1.0}),
        Resultat("b", "?", "non supporté", scores={"justesse": 0.0, "abstention": 0.0}),
    ]
    moyennes = synthese(resultats)
    assert moyennes["justesse"] == 0.5
    assert moyennes["abstention"] == 0.0
    assert moyennes["cloisonnement"] is None
