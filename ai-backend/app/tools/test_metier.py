from datetime import date
from decimal import Decimal

from app.chat.citations import citer
from app.tools import metier
from app.tools.data import Bail


def bail(lot: str, loyer: str, doc: str, actuel: str | None = None, avenant: str | None = None):
    return Bail(
        lot=lot, adresse=f"adresse {lot}", bailleur="SCI Les Arcades du Nord", preneur="ACIAM SAS",
        sous_locataire=None, loyer_initial=Decimal(loyer), loyer_actuel=Decimal(actuel or loyer),
        date_effet=date(2020, 9, 1), document_id=doc, nom_fichier=f"bail-{lot}.pdf",
        avenant_date_effet=date(2021, 4, 1) if avenant else None, avenant_document_id=avenant,
        avenant_nom_fichier="avenant.pdf" if avenant else None,
    )  # fmt: skip


def test_amounts_are_written_the_french_way():
    assert metier.eur(Decimal("720300")) == "720 300,00 €"
    assert metier.eur(Decimal("1284516.4")) == "1 284 516,40 €"


def test_leases_give_one_extract_per_row_and_a_total_from_all_pieces(monkeypatch):
    baux = [bail("3", "186000", "d3"), bail("12", "98400", "d12", "84000", avenant="av12")]
    monkeypatch.setattr(metier, "list_baux", lambda e, d: baux)
    *lignes, total = metier.extraits_baux("e", "c")
    assert "en vigueur 84 000,00 € depuis l'avenant du 01/04/2021" in lignes[1].text
    assert lignes[1].autres_pieces == (("av12", "avenant.pdf"),)
    assert "270 000,00 €" in total.text
    assert {total.document_id, *(d for d, _ in total.autres_pieces)} == {"d3", "d12", "av12"}


def test_a_single_row_has_no_total(monkeypatch):
    monkeypatch.setattr(metier, "list_baux", lambda e, d: [bail("3", "186000", "d3")])
    assert len(metier.extraits_baux("e", "c")) == 1


def test_citing_a_total_makes_all_its_pieces_sources(monkeypatch):
    baux = [bail("3", "186000", "d3"), bail("12", "98400", "d12", "84000", avenant="av12")]
    monkeypatch.setattr(metier, "list_baux", lambda e, d: baux)
    extraits = metier.extraits_baux("e", "c")
    c = citer("Total : 270 000,00 € (Extrait 3).", extraits)
    assert [s.document_id for s in c.sources] == ["d3", "d12", "av12"]
    assert c.texte == "Total : 270 000,00 € [1][2][3]."


def creance(creancier: str, nature: str, montant: str, doc: str):
    from app.tools.data import Creance

    return Creance(
        creancier=creancier, nature=nature, montant_declare=Decimal(montant),
        date_declaration=date(2022, 9, 22), document_id=doc, nom_fichier=f"{doc}.pdf",
    )  # fmt: skip


CREANCES = [
    creance("URSSAF", "privilegiee", "1284516.40", "u1"),
    creance("URSSAF", "chirographaire", "96233.15", "u2"),
    creance("Banque", "nantie", "7971313.65", "b"),
    creance("Textiles", "chirographaire", "2361045.90", "t"),
    creance("Arcades", "chirographaire", "412870.00", "a"),
]


def test_claims_give_a_total_per_nature_from_its_own_pieces(monkeypatch):
    monkeypatch.setattr(metier, "list_creances", lambda e, d: CREANCES)
    monkeypatch.setattr(metier, "has_piece_type", lambda e, d, t: False)
    natures = [h for h in metier.extraits_creances("e", "c") if "de nature" in h.text]
    chiro = next(h for h in natures if "chirographaire" in h.text)
    assert "(3 déclarations" in chiro.text
    assert "2 870 149,05 €" in chiro.text
    assert {chiro.document_id, *(d for d, _ in chiro.autres_pieces)} == {"u2", "t", "a"}
    assert len(natures) == 3


def test_top_creditors_add_up_a_creditor_s_declarations(monkeypatch):
    monkeypatch.setattr(metier, "list_creances", lambda e, d: CREANCES)
    monkeypatch.setattr(metier, "has_piece_type", lambda e, d, t: False)
    [top] = [h for h in metier.extraits_creances("e", "c") if "Principaux" in h.text]
    assert "1. Banque : 7 971 313,65 €" in top.text
    assert "3. URSSAF : 1 380 749,55 € (2 déclarations additionnées)" in top.text
    assert "Arcades" not in top.text


def test_no_ranking_when_the_list_already_gives_every_creditor(monkeypatch):
    monkeypatch.setattr(metier, "list_creances", lambda e, d: CREANCES[2:])
    monkeypatch.setattr(metier, "has_piece_type", lambda e, d, t: False)
    assert not [h for h in metier.extraits_creances("e", "c") if "Principaux" in h.text]


def declaration(dossier: str, creancier: str, nature: str, montant: str, doc: str):
    from app.tools.data import DeclarationPortefeuille

    return DeclarationPortefeuille(
        dossier_id=dossier, dossier=dossier.title(), creancier=creancier, nature=nature,
        montant_declare=Decimal(montant), date_declaration=date(2022, 9, 22),
        document_id=doc, nom_fichier=f"{doc}.pdf",
    )  # fmt: skip


def test_portfolio_claims_list_each_declaration_then_a_total_per_dossier(monkeypatch):
    lignes = [
        declaration("c", "URSSAF Nord", "privilegiee", "1284516.40", "u1"),
        declaration("c", "URSSAF Nord", "chirographaire", "96233.15", "u2"),
        declaration("g", "URSSAF Rhône", "privilegiee", "742118.60", "u3"),
    ]
    monkeypatch.setattr(metier, "portfolio_claims", lambda e, c, n, m: lignes)
    monkeypatch.setattr(metier, "has_piece_type", lambda e, d, t: False)
    extraits = metier.extraits_creances_portefeuille("e", creancier="urssaf")
    textes = [h.text for h in extraits]
    assert any("1 284 516,40 €" in t for t in textes)  # chaque déclaration, pas seulement le total
    total_c = next(h for h in extraits if "dossier C (2 déclarations" in h.text)
    assert "1 380 749,55 €" in total_c.text
    assert {total_c.document_id, *(d for d, _ in total_c.autres_pieces)} == {"u1", "u2"}
    assert [h.dossier_id for h in extraits] == ["c", "c", "c", "g", "g"]


def test_beyond_the_cap_only_totals_are_given(monkeypatch):
    lignes = [
        declaration("c", f"Créancier {i}", "chirographaire", "1000", f"d{i}") for i in range(60)
    ]
    monkeypatch.setattr(metier, "portfolio_claims", lambda e, c, n, m: lignes)
    monkeypatch.setattr(metier, "has_piece_type", lambda e, d, t: False)
    extraits = metier.extraits_creances_portefeuille("e")
    assert len(extraits) == 1
    assert "60 déclarations" in extraits[0].text


def test_platform_data_is_cited_but_never_a_source():
    from app.chat.citations import citer
    from app.chat.service import group_sources

    plateforme = metier._extrait_plateforme(
        "c", "Dossier Camaïeu : aucune pièce « état du passif »."
    )
    piece = metier._extrait("c", "Créance URSSAF", [("u1", "urssaf.pdf")])
    c = citer("Pas d'état du passif (Extrait 1). URSSAF (Extrait 2).", [plateforme, piece])
    assert [s.document_id for s in c.sources] == ["u1"]
    assert c.texte == "Pas d'état du passif (données de la plateforme). URSSAF [1]."
    assert plateforme in c.extraits
    assert group_sources([plateforme, piece])[0].document_id == "u1"
    assert len(group_sources([plateforme])) == 0


def test_missing_pieces_rejects_an_unknown_type():
    assert metier.extraits_pieces_manquantes("e", "pas un type") == []
