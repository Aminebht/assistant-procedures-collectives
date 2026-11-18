from decimal import Decimal

from app.chat.verification import chiffres_verifiables, indice

COMPTES = "Chiffre d'affaires 2021 : 342 812 456 €. Chiffre d'affaires 2022 : 301 200 000 €."


def test_figures_found_in_the_cited_pieces_count_and_computed_ones_do_not():
    # La réponse testée dans l'interface : deux chiffres des comptes, un écart calculé.
    reponse = "CA 2021 : 342,8 M€ [1] ; 2022 : 301,2 M€ [2]. Baisse de 41,6 M€ (≈ 12 %)."
    assert indice(reponse, [COMPTES]) == round(2 / 3, 3)


def test_a_rounded_amount_matches_within_its_written_precision():
    assert indice("342,8 M€", [COMPTES]) == 1.0
    assert indice("342,9 M€", [COMPTES]) == 0.0


def test_formats_are_compared_by_value():
    piece = "Prix de cession : 35 000 000 € ; créance 1.284.516,40 euros."
    assert indice("35 M€ et 1 284 516,40 €", [piece]) == 1.0


def test_dates_are_compared_whatever_their_format():
    piece = "Jugement du 28/04/2023, prêt échu le 15 octobre 2025."
    assert indice("Le 28 avril 2023, puis le 15/10/2025.", [piece]) == 1.0
    assert indice("Le 29 avril 2023.", [piece]) == 0.0


def test_years_small_numbers_percentages_and_footnotes_are_not_checked():
    assert chiffres_verifiables("En 2021, 3 magasins, 48 mois, 12 % [1] [2].") == []
    assert indice("En 2021, 3 magasins ont fermé [1].", [COMPTES]) is None


def test_an_amount_split_across_two_lines_of_the_pdf_is_still_found():
    avenant = "le loyer annuel est ramené de 98 400,00 € à 84\n000,00 €, soit 21 000,00 € HT"
    assert indice("Nouveau loyer : 84 000 €.", [avenant]) == 1.0


def test_amounts_keep_their_value():
    [montant] = chiffres_verifiables("1 446 salariés")
    assert montant.valeur == Decimal(1446)
