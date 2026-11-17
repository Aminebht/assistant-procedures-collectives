"""Génère les PDF du corpus, le seed de la base et le manifeste des pièces.

    cd corpus/build && uv run python generer.py

Écrit corpus/pdf/**, db/seed.sql et corpus/manifest.json. Le résultat est déterministe.
"""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import camaieu
import gosport
import orpea
from modele import Dossier, Piece, uid

RACINE = Path(__file__).resolve().parents[2]
PDF = RACINE / "corpus" / "pdf"
SEED = RACINE / "db" / "seed.sql"
MANIFESTE = RACINE / "corpus" / "manifest.json"

ETUDES = {
    "a": {"nom": "Étude A — Martin (fictive)", "slug": "etude-a"},
    "b": {"nom": "Étude B — Durand (fictive)", "slug": "etude-b"},
}
UTILISATEURS = [
    {"etude": "a", "email": "aj.martin@etude-a.test", "password": "motdepasse-a", "prenom": "Claire", "nom": "Martin"},
    {"etude": "b", "email": "aj.durand@etude-b.test", "password": "motdepasse-b", "prenom": "Paul", "nom": "Durand"},
]
MODULES = (camaieu, gosport, orpea)


def sql(valeur: object) -> str:
    if valeur is None:
        return "null"
    if isinstance(valeur, bool):
        return "true" if valeur else "false"
    if isinstance(valeur, int | Decimal):
        return str(valeur)
    if isinstance(valeur, date):
        return f"'{valeur.isoformat()}'"
    return "'" + str(valeur).replace("'", "''") + "'"


def insert(table: str, lignes: list[dict[str, object]]) -> str:
    if not lignes:
        return ""
    colonnes = list(lignes[0])
    valeurs = ",\n  ".join("(" + ", ".join(sql(ligne[c]) for c in colonnes) + ")" for ligne in lignes)
    return f"insert into {table} ({', '.join(colonnes)}) values\n  {valeurs};\n\n"


def main() -> None:
    dossiers: list[Dossier] = [m.DOSSIER for m in MODULES]
    pieces: list[Piece] = [p for m in MODULES for p in m.pieces()]
    assert len({p.chemin for p in pieces}) == len(pieces), "chemins en double"

    lignes_documents, manifeste = [], []
    for piece in pieces:
        chemin = PDF / piece.chemin
        pages = _ecrire(piece, chemin)
        lignes_documents.append({
            "id": piece.id,
            "dossier_id": uid("dossier", piece.dossier),
            "folder_id": uid("folder", piece.dossier, piece.dossier_rangement),
            "nom_fichier": piece.nom_fichier,
            "chemin": piece.chemin,
            "type_piece": piece.type_piece,
            "pages": pages,
            "taille_octets": chemin.stat().st_size,
        })
        manifeste.append({
            "cle": piece.cle, "id": piece.id, "dossier": piece.dossier, "nom_fichier": piece.nom_fichier,
            "chemin": piece.chemin, "type_piece": piece.type_piece, "pages": pages, "pages_scannees": len(piece.scans),
        })

    seed = ["-- Généré par corpus/build/generer.py : ne pas modifier à la main.\n\n"]
    seed.append(insert("etudes", [{"id": uid("etude", k), "slug": e["slug"], "nom": e["nom"]} for k, e in ETUDES.items()]))
    seed.append(
        "insert into users (id, etude_id, email, password_hash, prenom, nom) values\n  "
        + ",\n  ".join(
            f"({sql(uid('user', u['email']))}, {sql(uid('etude', u['etude']))}, {sql(u['email'])}, "
            f"crypt({sql(u['password'])}, gen_salt('bf')), {sql(u['prenom'])}, {sql(u['nom'])})"
            for u in UTILISATEURS
        )
        + ";\n\n"
    )
    seed.append(insert("dossiers", [{
        "id": d.id, "etude_id": uid("etude", d.etude), "nom": d.nom, "debiteur": d.debiteur,
        "siren": d.siren.replace(" ", ""), "procedure": d.procedure, "tribunal": d.tribunal,
        "date_ouverture": d.date_ouverture, "date_publication_bodacc": d.date_publication_bodacc,
        "numero_repertoire": d.numero_repertoire,
    } for d in dossiers]))
    seed.append(insert("folders", [
        {"id": uid("folder", d.cle, nom), "dossier_id": d.id, "parent_id": None, "nom": nom}
        for d in dossiers for nom in d.rangements
    ]))
    seed.append(insert("documents", lignes_documents))
    seed.append(insert("creances", [{
        "id": uid("creance", p.cle, str(i)), "dossier_id": uid("dossier", p.dossier), "creancier": c.creancier,
        "nature": c.nature, "montant_declare": c.montant, "date_declaration": c.date_declaration, "document_id": p.id,
    } for p in pieces for i, c in enumerate(p.creances)]))
    seed.append(insert("baux", [{
        "id": uid("bail", p.dossier, b.lot), "dossier_id": uid("dossier", p.dossier), "lot": b.lot, "adresse": b.adresse,
        "bailleur": b.bailleur, "preneur": b.preneur, "sous_locataire": b.sous_locataire,
        "loyer_annuel_ht": b.loyer, "date_effet": b.date_effet, "document_id": p.id,
    } for p in pieces for b in p.baux]))
    seed.append(insert("avenants_bail", [{
        "id": uid("avenant", p.cle), "bail_id": uid("bail", p.dossier, a.lot), "date_effet": a.date_effet,
        "ancien_loyer_annuel_ht": a.ancien, "nouveau_loyer_annuel_ht": a.nouveau, "document_id": p.id,
    } for p in pieces for a in p.avenants]))
    seed.append(insert("prets", [{
        "id": uid("pret", p.cle), "dossier_id": uid("dossier", p.dossier), "banque": pr.banque,
        "montant_initial": pr.montant, "taux_annuel": pr.taux, "duree_mois": pr.duree_mois,
        "date_debut": pr.debut, "date_fin": pr.fin, "echeance": pr.tableau[0].echeance,
        "periodicite": pr.periodicite, "document_id": p.id,
    } for p in pieces for pr in p.prets]))
    seed.append(_reunions())

    SEED.write_text("".join(seed), encoding="utf-8")
    MANIFESTE.write_text(json.dumps(manifeste, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    scannees = sum(1 for m in manifeste if m["pages_scannees"])
    print(f"{len(pieces)} pièces ({scannees} avec pages scannées), seed et manifeste écrits")


def _ecrire(piece: Piece, chemin: Path) -> int:
    from rendu import ecrire_pdf

    return ecrire_pdf(chemin, piece.html, source=piece.source, scans=piece.scans)


def _reunions() -> str:
    """Quelques réunions de la semaine en cours, pour que le calendrier ne soit pas vide."""
    lignes = [
        ("a", "camaieu", "Point avec le liquidateur sur les baux", "1 day 9 hours", "1 day 10 hours"),
        ("a", "gosport", "Suivi de l'exécution du plan de cession", "2 days 14 hours", "2 days 15 hours 30 minutes"),
        ("b", "orpea", "Réunion avec le bailleur du lot 103", "3 days 11 hours", "3 days 12 hours"),
    ]
    valeurs = ",\n  ".join(
        f"({sql(uid('etude', e))}, {sql(uid('dossier', d))}, {sql(sujet)}, "
        f"date_trunc('week', now() at time zone 'Europe/Paris') at time zone 'Europe/Paris' + interval '{debut}', "
        f"date_trunc('week', now() at time zone 'Europe/Paris') at time zone 'Europe/Paris' + interval '{fin}', "
        f"null, {sql(uid('user', 'aj.martin@etude-a.test' if e == 'a' else 'aj.durand@etude-b.test'))})"
        for e, d, sujet, debut, fin in lignes
    )
    return f"insert into reunions (etude_id, dossier_id, sujet, debut, fin, lien, created_by) values\n  {valeurs};\n"


if __name__ == "__main__":
    main()
