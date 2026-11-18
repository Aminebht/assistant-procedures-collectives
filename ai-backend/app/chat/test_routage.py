from datetime import date

import pytest

from app.chat import routage
from app.chat.routage import SANS_FILTRE, Seuils, appellations, choisir, dossiers_nommes
from app.config import Settings
from app.tools.data import Dossier


def dossier(id_: str, nom: str, debiteur: str) -> Dossier:
    return Dossier(
        id=id_,
        nom=nom,
        debiteur=debiteur,
        siren=None,
        procedure="redressement_judiciaire",
        tribunal="Tribunal de commerce",
        date_ouverture=date(2023, 1, 1),
        date_publication_bodacc=None,
        numero_repertoire="1",
    )


CAMAIEU = dossier("c", "Camaïeu", "ACIAM (enseigne Camaïeu)")
GOSPORT = dossier("g", "Go Sport", "Groupe Go Sport")
ETUDE_A = [CAMAIEU, GOSPORT]
VOYAGE = Seuils(plancher=0.40, ecart=0.07)


def test_appellations_split_the_debtor_and_its_trade_name():
    assert appellations(CAMAIEU) == {"camaieu", "aciam"}
    assert appellations(GOSPORT) == {"go sport", "groupe go sport"}
    assert appellations(dossier("o", "Orpea", "ORPEA SA")) == {"orpea"}


@pytest.mark.parametrize(
    ("question", "attendus"),
    [
        ("Quel est le passif de Camaïeu ?", ["c"]),
        ("quel est le passif de camaieu ?", ["c"]),
        ("Les loyers d'ACIAM ?", ["c"]),
        ("Résume les offres de reprise de Go Sport.", ["g"]),
        ("Compare Camaïeu et Go-Sport", ["c", "g"]),
        ("Quel prix pour la reprise par Intersport ?", []),
        ("Un magasin d'articles de sport ?", []),
        ("Quel est le passif d'Orpea ?", []),
    ],
)
def test_named_dossiers_are_found_in_whole_words_whatever_the_case(question, attendus):
    assert dossiers_nommes(question, ETUDE_A) == attendus


def test_a_clear_winner_is_kept_alone():
    # B6, « Quel prix pour Intersport ? » : Go Sport 0,553, Camaïeu 0,337.
    assert choisir({"c": 0.337, "g": 0.553}, VOYAGE, 3) == ["g"]


def test_a_near_tie_keeps_both_dossiers_best_first():
    # B7, « la créance déclarée par l'URSSAF » : déclarée dans les deux dossiers.
    assert choisir({"c": 0.619, "g": 0.627}, VOYAGE, 3) == ["g", "c"]


def test_nothing_above_the_floor_means_no_dossier():
    # C15b, « le passif d'Orpea » vu de l'étude A.
    assert choisir({"c": 0.343, "g": 0.261}, VOYAGE, 3) == []


def test_a_close_second_below_the_floor_is_not_kept():
    assert choisir({"c": 0.41, "g": 0.39}, VOYAGE, 3) == ["c"]


def test_the_cap_limits_the_number_of_dossiers():
    scores = {"a": 0.60, "b": 0.59, "c": 0.58, "d": 0.57}
    assert choisir(scores, VOYAGE, 3) == ["a", "b", "c"]


def test_an_uncalibrated_model_filters_nothing_but_zero_scores():
    # Mode lexical : scores BM25 non bornés, sans rapport avec le plancher du cosinus.
    assert choisir({"c": 6.7, "g": 2.1, "x": 0.0}, SANS_FILTRE, 3) == ["c", "g"]
    assert choisir({}, SANS_FILTRE, 3) == []


def test_thresholds_depend_on_the_vector_and_can_be_overridden():
    settings = Settings(_env_file=None)
    assert routage.seuils("dense-voyage-voyage-4-lite", settings) == VOYAGE
    assert routage.seuils("lexical", settings) == SANS_FILTRE
    reglage = Settings(_env_file=None, routage_plancher=0.3, routage_ecart=0.1)
    assert routage.seuils("dense-voyage-voyage-4-lite", reglage) == Seuils(0.3, 0.1)
