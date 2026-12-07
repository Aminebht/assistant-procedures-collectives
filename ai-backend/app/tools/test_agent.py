from datetime import date
from decimal import Decimal

from app.tools import agent
from app.tools.data import DeclarationPortefeuille, Dossier

NOMS = {"cam": "Camaïeu", "gos": "Go Sport"}
CTX = agent.Contexte("etude-a", {"Camaïeu": "cam", "Go Sport": "gos"}, None)


def dossier(publication: date | None = date(2022, 8, 10)) -> Dossier:
    return Dossier(
        id="cam", nom="Camaïeu", debiteur="Camaïeu International", siren=None,
        procedure="redressement_judiciaire", tribunal="Tribunal de commerce de Lille",
        date_ouverture=date(2022, 8, 2), date_publication_bodacc=publication,
        numero_repertoire="2022J00123",
    )  # fmt: skip


def creance(dossier_id: str, creancier: str, montant: str, le: date, doc: str):
    return DeclarationPortefeuille(
        dossier_id=dossier_id, dossier=NOMS.get(dossier_id, "Orpea"),
        creancier=creancier, nature="privilegiee", montant_declare=Decimal(montant),
        date_declaration=le, document_id=doc, nom_fichier=f"{doc}.pdf",
    )  # fmt: skip


CREANCES = [
    creance("cam", "URSSAF Nord-Pas-de-Calais", "1284516.40", date(2022, 9, 22), "u1"),
    creance("cam", "URSSAF Nord-Pas-de-Calais", "96233.15", date(2022, 10, 14), "u2"),
    creance("gos", "URSSAF Rhône-Alpes", "742118.60", date(2023, 3, 2), "u3"),
    creance("ext", "URSSAF Île-de-France", "3118902", date(2023, 4, 1), "u4"),
]


def test_two_months_are_added_and_clamped_to_the_end_of_the_month():
    assert agent.ajouter_mois(date(2022, 8, 10), 2) == date(2022, 10, 10)
    assert agent.ajouter_mois(date(2022, 12, 31), 2) == date(2023, 2, 28)


def test_dates_are_read_in_french_or_iso_form():
    assert agent.lire_date("14/10/2022") == agent.lire_date("2022-10-14") == date(2022, 10, 14)
    assert agent.lire_date("hier") is None


def test_the_deadline_says_which_declarations_are_late(monkeypatch):
    monkeypatch.setattr(agent, "get_dossier", lambda e, d: dossier())
    monkeypatch.setattr(agent, "portfolio_claims", lambda e, creancier=None: CREANCES)
    limite, premiere, complementaire = agent.calculer_delai(CTX, "Camaïeu", creancier="URSSAF")
    assert "jusqu'au 10/10/2022" in limite.text
    assert "43 jours après la publication" in premiere.text and "dans le délai" in premiere.text
    assert "65 jours après la publication" in complementaire.text
    assert "hors délai, 4 jours après la date limite" in complementaire.text
    assert complementaire.document_id == "u2"


def test_a_given_date_is_checked_against_the_deadline(monkeypatch):
    monkeypatch.setattr(agent, "get_dossier", lambda e, d: dossier(date(2023, 1, 27)))
    _, verdict = agent.calculer_delai(CTX, "Camaïeu", date_declaration="02/03/2023")
    assert (
        "34 jours" in verdict.text and "dans le délai (au plus tard le 27/03/2023)" in verdict.text
    )


def test_no_publication_date_and_unknown_dossier_are_messages(monkeypatch):
    monkeypatch.setattr(agent, "get_dossier", lambda e, d: dossier(None))
    assert "pas de date de publication" in agent.calculer_delai(CTX, "Camaïeu")
    assert agent.calculer_delai(CTX, "Orpea").startswith("Erreur : dossier inconnu")


def test_claim_totals_stay_within_the_open_dossiers(monkeypatch):
    monkeypatch.setattr(agent, "portfolio_claims", lambda e, creancier=None: CREANCES)
    extraits = agent.total_creances(CTX, creancier="URSSAF")
    textes = "\n".join(h.text for h in extraits)
    assert "1 380 749,55 €" in textes and "742 118,60 €" in textes
    assert "Île-de-France" not in textes and "3 118 902" not in textes
    assert "tous dossiers confondus (créancier « URSSAF ») : 2 122 868,15 €" in textes


def test_a_claim_total_in_one_dossier_cites_all_its_declarations(monkeypatch):
    monkeypatch.setattr(agent, "portfolio_claims", lambda e, creancier=None: CREANCES)
    *_, total = agent.total_creances(CTX, creancier="URSSAF", dossier="Camaïeu")
    assert "1 380 749,55 €" in total.text
    assert {total.document_id, *(d for d, _ in total.autres_pieces)} == {"u1", "u2"}


def test_required_arguments_and_unknown_ones_are_handled():
    assert agent.executer(CTX, "rechercher", {"dossier": "Camaïeu"}).startswith(
        "Erreur : paramètre requis manquant : requete"
    )
    assert agent.executer(CTX, "fiche_dossier", {"dossier": "Orpea", "x": 1}).startswith(
        "Erreur : dossier inconnu"
    )


def test_the_menu_restricts_the_dossier_choice():
    menu = {o["name"]: o for o in agent.menu(["Camaïeu"])}
    assert set(menu) == {
        "fiche_dossier",
        "rechercher",
        "lire_page",
        "total_creances",
        "calculer_delai",
    }
    assert menu["calculer_delai"]["parameters"]["properties"]["dossier"]["enum"] == ["Camaïeu"]


def test_optional_parameters_accept_null():
    menu = {o["name"]: o for o in agent.menu(["Camaïeu"])}
    dossier = menu["total_creances"]["parameters"]["properties"]["dossier"]
    assert dossier["type"] == ["string", "null"] and dossier["enum"] == ["Camaïeu", None]
    assert menu["calculer_delai"]["parameters"]["properties"]["dossier"]["type"] == "string"
    assert agent.executer(CTX, "rechercher", {"requete": "", "dossier": None}).startswith("Erreur")
