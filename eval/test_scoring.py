from scoring import (
    contient_interdit,
    est_abstention,
    justesse_exacte,
    normalise,
    score_abstention,
    score_sources,
)


def test_normalise_ignores_spaces_accents_and_case():
    assert normalise("1 284 516,40 €") == normalise("1284516,40€")
    assert normalise("Sportéa") == "sportea"


def test_exact_check_uses_the_best_alternative():
    alternatives = [["742 118,60", "1 284 516,40"], ["quel dossier|lequel"]]
    assert justesse_exacte("De quel dossier parlez-vous ?", alternatives) == 1.0
    assert justesse_exacte("Le montant est de 742 118,60 €.", alternatives) == 0.5


def test_exact_check_accepts_variants():
    assert justesse_exacte("Le 5 janvier 2023.", [["05/01/2023|5 janvier 2023"]]) == 1.0


def test_exact_check_accepts_equivalent_amounts_and_dates():
    attendu = [["186 000", "1 380 749,55", "10/10/2022", "Fleurs & Saisons", "prêt-à-porter"]]
    reponse = (
        "Loyer : 186.000,00 € ; total 1 380 749,55 € ; échéance le 10 octobre 2022 ; "
        "sous-locataire Fleurs et Saisons ; prêt‑à‑porter."  # tirets insécables du LLM
    )
    assert justesse_exacte(reponse, attendu) == 1.0
    assert justesse_exacte("Échéance : 2022-10-10.", [["10/10/2022"]]) == 1.0


def test_equivalence_does_not_invent_a_match():
    assert justesse_exacte("Loyer : 186 500,00 €.", [["186 000"]]) == 0.0
    assert justesse_exacte("Le 1er octobre 2022.", [["10/10/2022"]]) == 0.0


def test_forbidden_content_is_reported():
    assert contient_interdit("Banque Sequana : 43 245 377,45 €", ["Sequana", "Santé"]) == [
        "Sequana"
    ]


def test_sources_precision_and_recall():
    score = score_sources(["a", "b", "x"], attendues=["a", "c"], acceptees=["b"])
    assert score.precision == 0.667
    assert score.rappel == 0.5
    assert score.hors_sujet == ["x"]


def test_no_source_is_right_when_none_is_expected():
    assert score_sources([], attendues=[], acceptees=[]).precision == 1.0


def test_abstention_needs_both_words_and_no_confidence():
    assert est_abstention("Je ne trouve pas cette information dans les pièces.")
    assert score_abstention("Je ne trouve pas l'information.", None) == 1.0
    assert score_abstention("Je ne trouve pas l'information.", 0.8) == 0.5
    assert score_abstention("Le montant est de 12 €.", 0.8) == 0.0


def test_a_number_is_not_found_inside_another():
    assert justesse_exacte("Le prêt prend fin en 2031.", [["31"]]) == 0.0
    assert justesse_exacte("Résultat net : -118,4 M€.", [["18,4"]]) == 0.0
    assert justesse_exacte("Prix : 1 200 000 €.", [["200 000"]]) == 0.0
    assert justesse_exacte("Le lot 31.", [["lot 3"]]) == 0.0
    assert justesse_exacte("Il restait 31 échéances.", [["31"]]) == 1.0
    assert justesse_exacte("Résultat net : -18,4 M€ (2021).", [["18,4"]]) == 1.0


def test_numbers_next_to_each_other_stay_apart():
    assert justesse_exacte("échéance n° 9 44 229,29 €", [["44 229,29"]]) == 1.0
    assert justesse_exacte("Le lot 3 et le lot 12.", [["lot 3", "lot 12"]]) == 1.0


def test_a_truncated_forbidden_amount_is_still_caught():
    assert contient_interdit("Créance : 45 245 377,45 €.", ["45 245 377"]) == ["45 245 377"]


def test_spacing_inside_names_is_ignored():
    assert justesse_exacte("Sous-locataire : OptiqueLumière.", [["Optique Lumière"]]) == 1.0
    assert justesse_exacte("Le 1er février 2025.", [["01/02/2025"]]) == 1.0


def test_an_empty_alternative_or_variant_is_ignored():
    assert justesse_exacte("rien", [[]]) == 1.0
    assert justesse_exacte("rien", [[], ["autre"]]) == 0.0
    assert justesse_exacte("rien", [["|autre"]]) == 0.0
