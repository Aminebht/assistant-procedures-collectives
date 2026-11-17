"""Objets du corpus et petites fonctions de calcul et de mise en forme."""

import uuid
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

_NS = uuid.UUID("6f1c2d4e-8a3b-4c5d-9e7f-102030405060")

MOIS = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]


def uid(*parts: str) -> str:
    """Identifiant stable : le même corpus donne toujours les mêmes UUID."""
    return str(uuid.uuid5(_NS, "/".join(parts)))


def cents(x: Decimal | float | int) -> Decimal:
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def eur(x: Decimal | float | int, decimales: bool = True) -> str:
    """1284516.4 → « 1 284 516,40 € » (espaces simples, pour la recherche plein texte)."""
    valeur = cents(x)
    entier, _, frac = f"{abs(valeur):.2f}".partition(".")
    groupes = []
    while entier:
        groupes.insert(0, entier[-3:])
        entier = entier[:-3]
    texte = " ".join(groupes) + (f",{frac}" if decimales else "")
    return f"{'-' if valeur < 0 else ''}{texte} €"


def jma(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def long(d: date) -> str:
    jour = "1er" if d.day == 1 else str(d.day)
    return f"{jour} {MOIS[d.month - 1]} {d.year}"


def add_months(d: date, months: int) -> date:
    m = d.month - 1 + months
    return date(d.year + m // 12, m % 12 + 1, d.day)


@dataclass(frozen=True)
class Echeance:
    numero: int
    date: date
    echeance: Decimal
    interets: Decimal
    capital: Decimal
    restant_du: Decimal


def amortissement(
    montant: Decimal, taux_annuel: Decimal, duree_mois: int, debut: date, pas_mois: int
) -> list[Echeance]:
    """Échéances constantes ; la dernière solde le capital."""
    n = duree_mois // pas_mois
    r = taux_annuel / 100 * pas_mois / 12
    constante = cents(montant * r / (1 - (1 + r) ** -n))
    restant = montant
    lignes = []
    for i in range(1, n + 1):
        interets = cents(restant * r)
        capital = constante - interets if i < n else restant
        restant = restant - capital
        lignes.append(
            Echeance(i, add_months(debut, i * pas_mois), interets + capital, interets, capital, cents(restant))
        )
    return lignes


def restant_du_au(tableau: list[Echeance], au: date, montant: Decimal) -> tuple[Decimal, Echeance | None]:
    """Capital restant dû après la dernière échéance antérieure ou égale à `au`."""
    passees = [e for e in tableau if e.date <= au]
    if not passees:
        return montant, None
    return passees[-1].restant_du, passees[-1]


@dataclass
class Bail:
    lot: str
    adresse: str
    bailleur: str
    preneur: str
    sous_locataire: str | None
    loyer: Decimal
    date_effet: date


@dataclass
class Avenant:
    lot: str
    date_effet: date
    ancien: Decimal
    nouveau: Decimal


@dataclass
class Pret:
    banque: str
    montant: Decimal
    taux: Decimal
    duree_mois: int
    debut: date
    pas_mois: int

    @property
    def periodicite(self) -> str:
        return {1: "mensuelle", 3: "trimestrielle", 12: "annuelle"}[self.pas_mois]

    @property
    def tableau(self) -> list[Echeance]:
        return amortissement(self.montant, self.taux, self.duree_mois, self.debut, self.pas_mois)

    @property
    def fin(self) -> date:
        return add_months(self.debut, self.duree_mois)


@dataclass
class Creance:
    creancier: str
    nature: str
    montant: Decimal
    date_declaration: date


@dataclass
class Piece:
    cle: str
    dossier: str
    dossier_rangement: str
    nom_fichier: str
    chemin: str
    type_piece: str
    html: str
    source: str | None = None
    scans: list[tuple[str, bytes]] = field(default_factory=list)
    baux: list[Bail] = field(default_factory=list)
    avenants: list[Avenant] = field(default_factory=list)
    prets: list[Pret] = field(default_factory=list)
    creances: list[Creance] = field(default_factory=list)

    @property
    def id(self) -> str:
        return uid("document", self.cle)


@dataclass(frozen=True)
class Dossier:
    cle: str
    etude: str
    nom: str
    debiteur: str
    siren: str
    procedure: str
    tribunal: str
    date_ouverture: date
    date_publication_bodacc: date
    numero_repertoire: str
    rangements: tuple[str, ...]

    @property
    def id(self) -> str:
        return uid("dossier", self.cle)
