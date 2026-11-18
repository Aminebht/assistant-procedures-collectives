import pytest

from app.tools import data


@pytest.fixture
def no_database(monkeypatch):
    def connect():
        raise AssertionError("la base ne doit pas être interrogée")

    monkeypatch.setattr(data, "connect", connect)


def test_an_id_that_is_not_a_uuid_finds_nothing_without_querying(no_database):
    etude = "249dbf92-042c-5a49-8664-fca54724a873"
    assert data.list_dossiers("étude A") == []
    assert data.get_dossier(etude, "Camaïeu") is None
    assert data.list_creances(etude, "1; drop table creances") == []
    assert data.read_page(etude, "bail-lot-3.pdf", 1) is None
    assert data.list_baux(etude, "lot 3") == []
    assert data.list_prets("étude A", etude) == []
    assert data.has_piece_type(etude, "Orpea", "etat_du_passif") is False
    assert data.portfolio_claims("étude A") == []
    assert data.portfolio_dossiers("étude A") == []
    assert data.late_declarations("étude A") == []
    assert data.dossiers_without_piece("étude A", "bail") == []
    assert data.dossiers_without_piece(etude, "pas un type") == []
    assert data.count_structured(etude, ["Camaïeu"]) == {"baux": 0, "prets": 0, "creances": 0}
