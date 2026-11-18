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
