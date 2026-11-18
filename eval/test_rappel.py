from rappel import (
    ABSENT,
    AUTRE_DOSSIER,
    COUPE,
    ENVOYE,
    PLUS_BAS,
    PLUS_LOIN,
    VOISIN,
    Constat,
    Passage,
    classer,
    croiser,
    elements,
    meilleure,
)

A, B = "dossier-a", "dossier-b"


def passage(doc: str, position: int, text: str, dossier: str = A) -> Passage:
    return Passage(doc, position, dossier, f"{doc}.pdf", text)


RAPPORT = [
    passage("rapport", 0, "3. Les offres reçues : Intersport 35 M€, Frasers 10 M€"),
    passage("rapport", 1, "Outdoor Dauphiné 1 magasin et 780 000 € 18 salariés"),
    passage("rapport", 2, "4. Avis favorable à l'offre d'Intersport"),
]
OFFRE = [
    passage("offre", 0, "Prix proposé : 1 200 000 €. Reprise de 41"),
    passage("offre", 1, "salariés sur les 52 affectés aux magasins."),
]
AUTRE = [passage("autre", 0, "Passif d'Orpea : 220,3 M€", dossier=B)]
INDEX = RAPPORT + OFFRE + AUTRE


def etat(element: str, envoyes: list[Passage], classement: list[Passage] | None = None) -> str:
    return classer(element, envoyes, classement or [], INDEX, {A}).etat


def test_an_element_in_a_sent_passage_is_sent():
    assert etat("35 M€", [RAPPORT[0]]) == ENVOYE


def test_an_element_next_to_a_sent_passage_is_a_neighbour():
    assert etat("780 000", [RAPPORT[0]]) == VOISIN
    assert etat("780 000", [RAPPORT[2]]) == VOISIN


def test_a_neighbour_must_be_in_the_same_piece():
    assert etat("780 000", [OFFRE[0]], classement=[RAPPORT[1]]) == PLUS_BAS


def test_an_element_ranked_lower_gives_its_rank():
    constat = classer("780 000", [OFFRE[0]], [OFFRE[0], RAPPORT[2], RAPPORT[1]], INDEX, {A})
    assert (constat.etat, constat.rang) == (PLUS_BAS, 3)


def test_an_element_beyond_the_ranking_is_further_down():
    assert etat("Frasers", [OFFRE[1]]) == PLUS_LOIN


def test_an_element_only_in_another_dossier_is_reported_as_such():
    assert etat("220,3", [RAPPORT[0]]) == AUTRE_DOSSIER


def test_an_element_split_between_two_passages_is_cut():
    assert etat("41 salariés", [RAPPORT[0]]) == COUPE


def test_an_element_in_no_passage_is_absent():
    assert etat("720 300", [RAPPORT[0]]) == ABSENT


def test_abstention_wordings_are_not_searched():
    alternatives = [["ne trouve pas|aucune information"], ["Pimkie", "ne trouve pas"]]
    question = {"attendu_exact": alternatives}
    assert elements(question) == [["Pimkie"]]


def test_the_best_alternative_has_the_most_sent_elements():
    une = [Constat("a", ABSENT), Constat("b", ENVOYE)]
    deux = [Constat("c", ENVOYE), Constat("d", ENVOYE)]
    assert meilleure([une, deux]) == deux


def test_crossing_separates_unused_from_never_received():
    resultats = {"Q": [Constat("35 M€", ENVOYE), Constat("780 000", VOISIN)]}
    tableau = croiser(resultats, {"Q": "Il n'y a que Frasers."})
    assert tableau[(True, False)] == 1  # reçu, pas utilisé
    assert tableau[(False, False)] == 1  # jamais reçu
