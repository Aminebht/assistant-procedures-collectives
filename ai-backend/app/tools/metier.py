"""Outils métier proposés au LLM : les données structurées d'un dossier, calculées en SQL.

Chaque outil renvoie des extraits (`Hit`), comme la recherche : un par ligne, rattaché à sa
pièce d'origine, et un pour le total, rattaché à toutes les pièces qui le composent. Le LLM les
cite « (Extrait N) » comme les autres, et les pièces citées deviennent des sources.

L'étude n'est jamais un paramètre : le code l'injecte. Le dossier est choisi par le LLM parmi
les dossiers consultés, et son nom est ramené à son identifiant par le code.
"""

from collections.abc import Callable, Sequence
from datetime import date
from decimal import Decimal

from app.retrieval.search import Hit
from app.tools.data import (
    Bail,
    Creance,
    Pret,
    has_piece_type,
    list_baux,
    list_creances,
    list_prets,
)
from app.tools.registry import Tool, register

TYPE = "donnees_structurees"
NATURES = {"privilegiee": "privilégiée", "chirographaire": "chirographaire", "nantie": "nantie"}


def eur(montant: Decimal) -> str:
    """« 720 300,00 € » : la forme que le LLM recopiera et que l'indice de vérification lit."""
    entier, decimales = f"{montant:,.2f}".split(".")
    return f"{entier.replace(',', ' ')},{decimales} €"


def jour(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def extraits_baux(etude_id: str, dossier_id: str) -> list[Hit]:
    baux = [b for b in list_baux(etude_id, dossier_id) if b.document_id]
    lignes = [_extrait(dossier_id, _texte_bail(b), _pieces_bail(b)) for b in baux]
    if len(baux) < 2:
        return lignes  # un total d'une seule ligne n'apprend rien
    total = sum((b.loyer_actuel for b in baux), Decimal(0))
    texte = (
        f"Total des loyers annuels HT en vigueur des {len(baux)} baux du dossier "
        f"(avenants appliqués), calculé : {eur(total)}"
    )
    return [*lignes, _extrait(dossier_id, texte, [p for b in baux for p in _pieces_bail(b)])]


def extraits_prets(etude_id: str, dossier_id: str) -> list[Hit]:
    prets = [p for p in list_prets(etude_id, dossier_id) if p.document_id]
    return [_extrait(dossier_id, _texte_pret(p), [(p.document_id, p.nom_fichier)]) for p in prets]


def extraits_creances(etude_id: str, dossier_id: str) -> list[Hit]:
    creances = [c for c in list_creances(etude_id, dossier_id) if c.document_id]
    # Montant déclaré ≠ montant admis : si un état du passif existe, il peut retenir autre chose.
    nuance = ""
    if creances and has_piece_type(etude_id, dossier_id, "etat_du_passif"):
        nuance = " (un état du passif figure au dossier : le montant admis peut différer)"
    lignes = [
        _extrait(dossier_id, _texte_creance(c) + nuance, [(c.document_id, c.nom_fichier)])
        for c in creances
    ]
    if len(creances) < 2:
        return lignes  # un total d'une seule ligne n'apprend rien
    total = sum((c.montant_declare for c in creances), Decimal(0))
    texte = (
        f"Total des montants déclarés ({len(creances)} déclarations de créance, avant "
        f"vérification du passif), calculé : {eur(total)}"
    )
    pieces = [(c.document_id, c.nom_fichier) for c in creances]
    return [*lignes, _extrait(dossier_id, texte, pieces)]


def _texte_bail(b: Bail) -> str:
    if b.avenant_date_effet:
        loyer = (
            f"loyer annuel HT initial {eur(b.loyer_initial)}, en vigueur {eur(b.loyer_actuel)} "
            f"depuis l'avenant du {jour(b.avenant_date_effet)}"
        )
    else:
        loyer = f"loyer annuel HT en vigueur {eur(b.loyer_actuel)}"
    return (
        f"Bail du lot {b.lot} — {b.adresse} — bailleur : {b.bailleur} — preneur : {b.preneur} "
        f"— sous-locataire : {b.sous_locataire or 'aucun'} — {loyer} (bail du {jour(b.date_effet)})"
    )


def _pieces_bail(b: Bail) -> list[tuple[str, str]]:
    pieces = [(b.document_id or "", b.nom_fichier or "")]
    if b.avenant_document_id:
        pieces.append((b.avenant_document_id, b.avenant_nom_fichier or ""))
    return pieces


def _texte_pret(p: Pret) -> str:
    taux = f"{p.taux_annuel.normalize():f}".replace(".", ",")
    return (
        f"Prêt {p.banque} — montant initial {eur(p.montant_initial)} — taux annuel {taux} % — "
        f"durée {p.duree_mois} mois, du {jour(p.date_debut)} au {jour(p.date_fin)} — "
        f"échéances {p.periodicite}s de {eur(p.echeance)}"
    )


def _texte_creance(c: Creance) -> str:
    return (
        f"Créance déclarée par {c.creancier} — nature : {NATURES.get(c.nature, c.nature)} — "
        f"montant déclaré {eur(c.montant_declare)} — déclarée le {jour(c.date_declaration)}"
    )


def _extrait(dossier_id: str, texte: str, pieces: Sequence[tuple[str, str]]) -> Hit:
    """Un extrait de données structurées, rattaché à sa première pièce et aux suivantes."""
    pieces = list(dict.fromkeys(pieces))
    (document_id, nom_fichier), *autres = pieces
    return Hit(
        score=1.0,
        document_id=document_id,
        nom_fichier=nom_fichier,
        type_piece=TYPE,
        page=1,
        text=texte,
        dossier_id=dossier_id,
        autres_pieces=tuple(autres),
    )


_DOSSIER = {"type": "string", "description": "nom du dossier, parmi les dossiers consultés"}


def _outil(nom: str, table: str, description: str, run: Callable[[str, str], list[Hit]]) -> None:
    TABLES[nom] = table
    register(
        Tool(
            name=nom,
            description=description,
            parameters={
                "type": "object",
                "properties": {"dossier": _DOSSIER},
                "required": ["dossier"],
            },
            run=run,
        )
    )


# Outil → table dont il lit les données : sans ligne pour les dossiers consultés, pas proposé.
TABLES: dict[str, str] = {}
_outil(
    "lister_baux",
    "baux",
    "Baux d'un dossier : lot, adresse, bailleur, sous-locataire, loyer annuel HT en vigueur "
    "(avenants appliqués) et total des loyers, calculés depuis les pièces.",
    extraits_baux,
)
_outil(
    "lister_prets",
    "prets",
    "Prêts d'un dossier : banque, montant initial, taux, durée, dates de début et de fin, "
    "montant et périodicité des échéances.",
    extraits_prets,
)
_outil(
    "lister_creances",
    "creances",
    "Créances déclarées dans un dossier : créancier, nature, montant déclaré, date de "
    "déclaration, et total des montants déclarés (avant vérification du passif).",
    extraits_creances,
)
