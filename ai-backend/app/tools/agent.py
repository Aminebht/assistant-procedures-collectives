"""Outils de la boucle d'appels : fiche_dossier, rechercher, lire_page, total_creances,
calculer_delai.

Le LLM les appelle en plusieurs tours (`app/chat/service.py`) : il voit le résultat d'un outil
avant de choisir le suivant. Comme les outils métier, chacun renvoie des extraits (`Hit`) que
la réponse cite, ou un message (str) quand la demande est impossible. L'étude n'est jamais un
paramètre : le code l'impose (`Contexte`), et un dossier se choisit dans une liste fermée.

Les calculs (totaux, date limite, jours écoulés) sont faits ici, pas par le LLM.
"""

import calendar
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from app.chat.prompt import fiche
from app.embeddings import EmbeddingProvider
from app.retrieval.search import Hit, query_vector, search_vector
from app.tools.data import find_document, get_dossier, portfolio_claims, read_page
from app.tools.metier import NATURES, _extrait, _extrait_plateforme, eur, jour

# Délai de déclaration des créances : deux mois à compter de la publication du jugement
# d'ouverture au BODACC (art. R. 622-24 du code de commerce).
DELAI_MOIS = 2
PASSAGES_PAR_RECHERCHE = 5
CARACTERES_PAGE = 4000


@dataclass(frozen=True)
class Contexte:
    """Ce que le code impose à chaque outil : l'étude, les dossiers ouverts au LLM (nom → id)."""

    etude_id: str
    dossiers: dict[str, str]
    embedder: EmbeddingProvider | None


def _dossier(ctx: Contexte, nom: str | None) -> str | None:
    return ctx.dossiers.get(nom or "")


def _erreur_dossier(ctx: Contexte) -> str:
    return f"Erreur : dossier inconnu. Dossiers possibles : {', '.join(ctx.dossiers)}."


def ajouter_mois(depart: date, mois: int) -> date:
    """`depart` + `mois`, ramené au dernier jour du mois s'il n'existe pas (31 → 30)."""
    rang = depart.month - 1 + mois
    annee, mois_cible = depart.year + rang // 12, rang % 12 + 1
    return date(annee, mois_cible, min(depart.day, calendar.monthrange(annee, mois_cible)[1]))


def lire_date(texte: str) -> date | None:
    for forme in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(texte.strip(), forme).date()
        except ValueError:
            continue
    return None


def fiche_dossier(ctx: Contexte, dossier: str | None = None) -> list[Hit] | str:
    dossier_id = _dossier(ctx, dossier)
    if dossier_id is None:
        return _erreur_dossier(ctx)
    fiche_ = get_dossier(ctx.etude_id, dossier_id)
    if fiche_ is None:
        return _erreur_dossier(ctx)
    return [_extrait_plateforme(dossier_id, "Fiche du dossier " + fiche(fiche_).removeprefix("- "))]


def rechercher(ctx: Contexte, requete: str = "", dossier: str | None = None) -> list[Hit] | str:
    requete = (requete or "").strip()[:300]
    if not requete:
        return "Erreur : paramètre requis manquant : requete."
    if dossier:
        dossier_id = _dossier(ctx, dossier)
        if dossier_id is None:
            return _erreur_dossier(ctx)
        perimetre: str | list[str] = dossier_id
    else:
        perimetre = list(ctx.dossiers.values())
    vecteur = query_vector(requete, ctx.embedder)
    return search_vector(
        vecteur, etude_id=ctx.etude_id, dossiers=perimetre, limit=PASSAGES_PAR_RECHERCHE
    )


def lire_page(
    ctx: Contexte, piece: str = "", page: int = 1, dossier: str | None = None
) -> list[Hit] | str:
    ids = [_dossier(ctx, dossier)] if dossier else list(ctx.dossiers.values())
    if None in ids:
        return _erreur_dossier(ctx)
    trouvee = find_document(ctx.etude_id, [i for i in ids if i], piece or "")
    if trouvee is None:
        return (
            "Erreur : pièce inconnue ; donne son nom de fichier exact, tel qu'un extrait le cite."
        )
    if not isinstance(page, int) or isinstance(page, bool):
        return "Erreur : « page » doit être un nombre entier."
    texte = read_page(ctx.etude_id, trouvee.id, page)
    if texte is None:
        return f"Erreur : la pièce {trouvee.nom_fichier} n'a pas de page {page}."
    return [
        Hit(
            score=1.0,
            document_id=trouvee.id,
            nom_fichier=trouvee.nom_fichier,
            type_piece=trouvee.type_piece,
            page=page,
            text=texte[:CARACTERES_PAGE],
            dossier_id=trouvee.dossier_id,
        )
    ]


def total_creances(
    ctx: Contexte, creancier: str | None = None, dossier: str | None = None
) -> list[Hit] | str:
    """Chaque déclaration du créancier, puis le total par dossier et le total général."""
    if dossier:
        dossier_id = _dossier(ctx, dossier)
        if dossier_id is None:
            return _erreur_dossier(ctx)
        ids = {dossier_id}
    else:
        ids = set(ctx.dossiers.values())
    lignes = [
        c
        for c in portfolio_claims(ctx.etude_id, creancier=(creancier or "").strip()[:100] or None)
        if c.dossier_id in ids
    ]
    if not lignes:
        return "Aucune créance déclarée ne correspond."
    extraits: list[Hit] = []
    par_dossier: dict[str, list] = {}
    for c in lignes:
        par_dossier.setdefault(c.dossier_id, []).append(c)
        extraits.append(
            _extrait(
                c.dossier_id,
                f"Créance déclarée par {c.creancier} — nature : "
                f"{NATURES.get(c.nature, c.nature)} — montant déclaré {eur(c.montant_declare)} "
                f"— déclarée le {jour(c.date_declaration)}",
                [(c.document_id or "", c.nom_fichier or "")],
            )
        )
    for dossier_id, groupe in par_dossier.items():
        total = sum((c.montant_declare for c in groupe), Decimal(0))
        extraits.append(
            _extrait(
                dossier_id,
                f"Total calculé des créances déclarées{_pour(creancier)} dans le dossier "
                f"{groupe[0].dossier} ({len(groupe)} déclaration{'s' if len(groupe) > 1 else ''}) "
                f": {eur(total)}",
                [(c.document_id or "", c.nom_fichier or "") for c in groupe],
            )
        )
    if len(par_dossier) > 1:
        total = sum((c.montant_declare for c in lignes), Decimal(0))
        extraits.append(
            _extrait_plateforme(
                "", f"Total calculé, tous dossiers confondus{_pour(creancier)} : {eur(total)}"
            )
        )
    return extraits


def _pour(creancier: str | None) -> str:
    return f" (créancier « {creancier.strip()} »)" if creancier and creancier.strip() else ""


def calculer_delai(
    ctx: Contexte,
    dossier: str | None = None,
    date_declaration: str | None = None,
    creancier: str | None = None,
) -> list[Hit] | str:
    """Date limite de déclaration (publication au BODACC + deux mois) ; pour une date donnée,
    ou pour chaque déclaration du dossier (filtrée par créancier) : dans le délai ou non, et le
    nombre de jours écoulés depuis la publication."""
    dossier_id = _dossier(ctx, dossier)
    if dossier_id is None:
        return _erreur_dossier(ctx)
    fiche_ = get_dossier(ctx.etude_id, dossier_id)
    if fiche_ is None:
        return _erreur_dossier(ctx)
    publication = fiche_.date_publication_bodacc
    if publication is None:
        return f"Le dossier {fiche_.nom} n'a pas de date de publication au BODACC."
    limite = ajouter_mois(publication, DELAI_MOIS)
    extraits = [
        _extrait_plateforme(
            dossier_id,
            f"Dossier {fiche_.nom} : jugement d'ouverture publié au BODACC le "
            f"{jour(publication)} ; délai de déclaration des créances (deux mois, "
            f"art. R. 622-24 du code de commerce) jusqu'au {jour(limite)} inclus.",
        )
    ]
    if date_declaration:
        declaree = lire_date(date_declaration)
        if declaree is None:
            return "Erreur : « date_declaration » doit être au format JJ/MM/AAAA."
        extraits.append(_extrait_plateforme(dossier_id, _verdict(declaree, publication, limite)))
        return extraits
    for c in portfolio_claims(ctx.etude_id, creancier=(creancier or "").strip()[:100] or None):
        if c.dossier_id != dossier_id:
            continue
        extraits.append(
            _extrait(
                dossier_id,
                f"Déclaration de {c.creancier} ({eur(c.montant_declare)}) : "
                + _verdict(c.date_declaration, publication, limite),
                [(c.document_id or "", c.nom_fichier or "")],
            )
        )
    return extraits


def _verdict(declaree: date, publication: date, limite: date) -> str:
    jours = (declaree - publication).days
    if declaree <= limite:
        etat = f"dans le délai (au plus tard le {jour(limite)})"
    else:
        etat = (
            f"hors délai, {(declaree - limite).days} jours après la date limite du {jour(limite)} "
            f"(à vérifier : relevé de forclusion, créancier à l'étranger…)"
        )
    return f"déclarée le {jour(declaree)}, {jours} jours après la publication au BODACC : {etat}."


_DOSSIER = {"type": "string", "description": "nom du dossier"}
_CREANCIER = {"type": "string", "description": "nom ou partie du nom du créancier (ex. URSSAF)"}

# nom → (description, schéma JSON des paramètres, fonction)
OUTILS: dict[str, tuple[str, dict, Callable[..., list[Hit] | str]]] = {
    "fiche_dossier": (
        "Fiche d'un dossier sur la plateforme : débiteur, procédure, tribunal, date "
        "d'ouverture, date de publication du jugement au BODACC.",
        {"type": "object", "properties": {"dossier": _DOSSIER}, "required": ["dossier"]},
        fiche_dossier,
    ),
    "rechercher": (
        "Recherche des passages de pièces par le sens (déclarations, état du passif, contrats, "
        "comptes rendus…). Une requête précise par sujet ; relance avec d'autres mots si besoin.",
        {
            "type": "object",
            "properties": {
                "requete": {"type": "string", "description": "ce qu'il faut trouver"},
                "dossier": _DOSSIER,
            },
            "required": ["requete"],
        },
        rechercher,
    ),
    "lire_page": (
        "Texte complet d'une page d'une pièce, désignée par son nom de fichier (tel que cité "
        "dans un extrait) : pour lire un tableau ou un détail autour d'un passage.",
        {
            "type": "object",
            "properties": {
                "piece": {"type": "string", "description": "nom de fichier de la pièce"},
                "page": {"type": "integer", "description": "numéro de page, à partir de 1"},
                "dossier": _DOSSIER,
            },
            "required": ["piece", "page"],
        },
        lire_page,
    ),
    "total_creances": (
        "Créances déclarées, filtrées par créancier : chaque déclaration (montant, nature, "
        "date) et le total calculé par dossier ; sans dossier, dans tous les dossiers.",
        {
            "type": "object",
            "properties": {"creancier": _CREANCIER, "dossier": _DOSSIER},
        },
        total_creances,
    ),
    "calculer_delai": (
        "Délai légal de déclaration des créances d'un dossier : date limite (publication au "
        "BODACC + deux mois) et, pour chaque déclaration (filtrée par créancier) ou pour une "
        "date donnée, dans le délai ou non et jours écoulés depuis la publication.",
        {
            "type": "object",
            "properties": {
                "dossier": _DOSSIER,
                "creancier": _CREANCIER,
                "date_declaration": {"type": "string", "description": "JJ/MM/AAAA, facultatif"},
            },
            "required": ["dossier"],
        },
        calculer_delai,
    ),
}


def menu(dossiers: list[str]) -> list[dict]:
    """Les cinq outils, le choix du dossier restreint aux dossiers ouverts au LLM. Un paramètre
    facultatif accepte null : gpt-oss l'envoie souvent ainsi, et Groq refuse (400) un appel qui
    ne respecte pas le schéma (mesuré sur D5 du jeu multi-étapes)."""
    outils = []
    for nom, (description, schema, _) in OUTILS.items():
        proprietes = dict(schema["properties"])
        if "dossier" in proprietes:
            proprietes["dossier"] = {**proprietes["dossier"], "enum": dossiers}
        for cle, regle in proprietes.items():
            if cle not in schema.get("required", []):
                regle = {**regle, "type": [regle["type"], "null"]}
                if "enum" in regle:
                    regle["enum"] = [*regle["enum"], None]
                proprietes[cle] = regle
        outils.append(
            {
                "name": nom,
                "description": description,
                "parameters": {**schema, "properties": proprietes},
            }
        )
    return outils


def executer(ctx: Contexte, nom: str, arguments: dict) -> list[Hit] | str:
    """Lance un outil ; un argument inattendu est ignoré, une erreur devient un message."""
    _, schema, fonction = OUTILS[nom]
    connus = {
        k: v for k, v in arguments.items() if k in schema["properties"] and v not in (None, "")
    }
    manquants = [k for k in schema.get("required", []) if k not in connus]
    if manquants:
        return f"Erreur : paramètre requis manquant : {', '.join(manquants)}."
    return fonction(ctx, **connus)
