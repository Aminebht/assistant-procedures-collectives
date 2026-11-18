from app.chat.citations import citer, est_abstention
from app.retrieval.search import Hit


def extrait(doc: str, page: int = 1) -> Hit:
    return Hit(0.5, doc, f"{doc}.pdf", "bail", page, "texte")


# Extraits 1 et 3 : même pièce (bail-12), pages 1 et 2.
EXTRAITS = [extrait("bail-12"), extrait("bodacc"), extrait("bail-12", 2), extrait("comptes")]


def test_only_cited_pieces_are_sources_numbered_in_citation_order():
    c = citer("Loyer : 84 000 € (Extrait 4). Avant l'avenant : 98 400 € (Extrait 1).", EXTRAITS)
    assert [(s.document_id, s.pages) for s in c.sources] == [("comptes", [1]), ("bail-12", [1])]
    assert c.texte == "Loyer : 84 000 € [1]. Avant l'avenant : 98 400 € [2]."


def test_two_extracts_of_the_same_piece_share_one_footnote():
    c = citer("A (Extrait 1), B (Extrait 3).", EXTRAITS)
    assert [(s.document_id, s.pages) for s in c.sources] == [("bail-12", [1, 2])]
    assert c.texte == "A [1], B [1]."


def test_citation_variants_written_by_the_llm():
    assert citer("35 M€ (extrait 1, 2).", EXTRAITS).texte == "35 M€ [1][2]."
    assert citer("Voir Extraits 2 et 4.", EXTRAITS).texte == "Voir [1][2]."
    assert citer("Voir (Extraits 2 à 4)", EXTRAITS).texte == "Voir [1][2][3]"
    assert citer("| 342,8 | Extrait 4 |", EXTRAITS).texte == "| 342,8 | [1] |"
    assert citer("(Extrait 4, p. 1)", EXTRAITS).texte == "([1], p. 1)"
    # Tiret insécable (U+2011), tel que gpt-oss l'écrit dans un intervalle.
    assert citer("(Extraits 2\u20114)", EXTRAITS).texte == "[1][2][3]"
    assert citer("(Extraits 1, 3\u20114)", EXTRAITS).texte == "[1][2]"


def test_invented_extract_numbers_are_ignored():
    c = citer("Chiffre (Extrait 9).", EXTRAITS)
    assert c.sources == []
    assert c.texte == "Chiffre (Extrait 9)."


def test_an_answer_without_citation_has_no_cited_source():
    assert citer("Je ne trouve pas l'information dans les pièces.", EXTRAITS).sources == []


def test_abstention_is_only_judged_on_uncited_answers():
    assert est_abstention("Je ne trouve pas l’information dans les pièces.")
    assert est_abstention("Aucune information sur l'indemnité d'éviction.")
    # Réponse juste et citée qui contient « ne figure pas » : ses sources restent.
    reponse = "Le lot 12 ne figure pas parmi les baux sous-loués (Extrait 1)."
    assert citer(reponse, EXTRAITS).sources
