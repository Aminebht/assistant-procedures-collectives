"""Rappel de la recherche, sans LLM : les faits attendus sont-ils dans les passages envoyés ?

    make rappel [SET=eval/preparation.yaml] [RAPPEL_ARGS="--ids A1,A4 --reponses <résultat.json>"]

L'éval note la réponse ; elle ne dit pas si un fait manque parce que le LLM ne l'a jamais reçu
ou parce qu'il l'a reçu et mal utilisé. Ici, chaque élément de `attendu_exact` est cherché dans
les passages que la recherche donne au LLM (le code de la réponse, `rechercher`), puis, s'il n'y
est pas, là où il se trouve dans l'index :

- envoyé : dans un passage envoyé au LLM ;
- voisin : dans le passage d'avant ou d'après un passage envoyé, dans la même pièce ;
- plus bas (rang r) : dans les dossiers cherchés, parmi les 40 premiers passages de la recherche ;
- plus loin : dans les dossiers cherchés, au-delà des 40 premiers ;
- autre dossier : seulement dans un dossier que le choix du dossier n'a pas retenu ;
- coupé : dans aucun passage, mais à cheval sur deux passages qui se suivent ;
- absent : dans aucun passage (chiffre calculé par un outil, page scannée, texte mal extrait).

Les passages seulement : les outils métier et la fiche du dossier demandent l'analyse par le LLM,
hors de cette mesure. Les éléments d'abstention (« ne trouve pas ») ne sont pas cherchés.
`--reponses` croise avec les réponses d'une éval : un fait envoyé absent de la réponse a été reçu
et pas utilisé.

Tourne dans l'environnement du ai-backend, dont il importe la recherche ; les questions sont
vectorisées par le cache des embeddings (aucun appel nouveau pour une question déjà posée).
"""

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import yaml

from scoring import est_abstention, present

ENVOYE = "envoyé"
VOISIN = "voisin"
PLUS_BAS = "plus bas"
PLUS_LOIN = "plus loin"
AUTRE_DOSSIER = "autre dossier"
COUPE = "coupé"
ABSENT = "absent"
ETATS = [ENVOYE, VOISIN, PLUS_BAS, PLUS_LOIN, AUTRE_DOSSIER, COUPE, ABSENT]
PROFONDEUR = 40

RACINE = Path(__file__).resolve().parents[1]
RESULTATS = RACINE / "eval" / "resultats"


@dataclass(frozen=True)
class Passage:
    document_id: str
    position: int
    dossier_id: str
    nom_fichier: str
    text: str

    @property
    def cle(self) -> tuple[str, int]:
        return (self.document_id, self.position)

    def lieu(self) -> str:
        return f"{self.nom_fichier}, passage {self.position + 1}"


@dataclass(frozen=True)
class Constat:
    element: str
    etat: str
    lieu: str = ""
    rang: int | None = None


def classer(
    element: str,
    envoyes: list[Passage],
    classement: list[Passage],
    index: list[Passage],
    cherches: set[str],
) -> Constat:
    """Où se trouve l'élément, du plus proche du LLM au plus loin (voir la docstring du module)."""
    rangs = {p.cle: r for r, p in enumerate(classement, start=1)}
    for p in envoyes:
        if present(element, p.text):
            return Constat(element, ENVOYE, p.lieu(), rangs.get(p.cle))
    trouves = [p for p in index if present(element, p.text)]
    voisins = {(p.document_id, p.position + d) for p in envoyes for d in (-1, 1)}
    for p in trouves:
        if p.cle in voisins:
            return Constat(element, VOISIN, p.lieu(), rangs.get(p.cle))
    for p in classement:
        if present(element, p.text):
            return Constat(element, PLUS_BAS, p.lieu(), rangs[p.cle])
    for p in trouves:
        if p.dossier_id in cherches:
            return Constat(element, PLUS_LOIN, p.lieu())
    if trouves:
        return Constat(element, AUTRE_DOSSIER, trouves[0].lieu())
    for a, b in zip(index, index[1:], strict=False):
        if a.document_id == b.document_id and present(element, f"{a.text} {b.text}"):
            return Constat(element, COUPE, f"{a.lieu()} et {b.position + 1}")
    return Constat(element, ABSENT)


def elements(question: dict) -> list[list[str]]:
    """Les alternatives de `attendu_exact`, sans les formulations d'abstention."""
    alternatives = [
        [e for e in alt if not est_abstention(e)] for alt in question.get("attendu_exact", [])
    ]
    return [alt for alt in alternatives if alt]


def meilleure(constats: list[list[Constat]]) -> list[Constat]:
    """L'alternative qui a le plus d'éléments envoyés (la première à égalité)."""
    return max(constats, key=lambda c: sum(x.etat == ENVOYE for x in c))


# --- Lecture de l'index et des dossiers (environnement du ai-backend) -------------------


def _contexte():
    from app.chat.service import rechercher
    from app.embeddings import get_embedder
    from app.retrieval.search import passages_indexes, query_vector, search_vector
    from app.tools.data import connect

    return rechercher, get_embedder, passages_indexes, query_vector, search_vector, connect


def _dossiers(connect) -> dict[str, tuple[str, str]]:
    """Clé du jeu de questions (« camaieu ») → (étude, dossier)."""
    from run_eval import NOM_DU_DOSSIER

    with connect() as conn:
        rows = conn.execute("select id::text, etude_id::text, nom from dossiers").fetchall()
    par_nom = {r["nom"]: (r["etude_id"], r["id"]) for r in rows}
    return {cle: par_nom[nom] for cle, nom in NOM_DU_DOSSIER.items() if nom in par_nom}


def mesurer(questions: list[dict]) -> dict[str, list[Constat]]:
    from run_eval import ETUDE_DU_DOSSIER

    rechercher, get_embedder, passages_indexes, query_vector, search_vector, connect = _contexte()
    embedder = get_embedder()
    dossiers = _dossiers(connect)
    etudes: dict[str, tuple[str, list[str]]] = {}
    for cle, (etude, dossier) in dossiers.items():
        utilisateur = ETUDE_DU_DOSSIER[cle]
        etudes.setdefault(utilisateur, (etude, []))[1].append(dossier)
    index_par_etude = {
        u: [
            Passage(p.document_id, p.position, p.dossier_id, p.nom_fichier, p.text)
            for p in passages_indexes(etude_id=etude, dossiers=ids)
        ]
        for u, (etude, ids) in etudes.items()
    }

    resultats: dict[str, list[Constat]] = {}
    for q in questions:
        alternatives = elements(q)
        if not alternatives:
            continue
        etude, tous = etudes[q["utilisateur"]]
        index = index_par_etude[q["utilisateur"]]
        par_texte = {(p.document_id, p.text): p for p in index}
        dossier_id = dossiers[q["dossier"]][1] if q.get("dossier") else None
        recherche = rechercher(etude, dossier_id, q["question"], embedder)
        envoyes = [par_texte[(h.document_id, h.text)] for h in recherche.hits]
        cherches = recherche.dossiers_cherches or tous
        query = query_vector(q["question"], embedder)
        larges = search_vector(query, etude_id=etude, dossiers=cherches, limit=PROFONDEUR)
        classement = [par_texte[(h.document_id, h.text)] for h in larges]
        constats = [
            [classer(e, envoyes, classement, index, set(recherche.dossiers_cherches)) for e in alt]
            for alt in alternatives
        ]
        resultats[q["id"]] = meilleure(constats)
    return resultats


# --- Rapport ---------------------------------------------------------------------------------


def croiser(resultats: dict[str, list[Constat]], reponses: dict[str, str]) -> Counter:
    """(envoyé ou non, dans la réponse ou non) pour chaque élément d'une question répondue."""
    tableau: Counter = Counter()
    for qid, constats in resultats.items():
        if qid not in reponses:
            continue
        for c in constats:
            tableau[(c.etat == ENVOYE, present(c.element, reponses[qid]))] += 1
    return tableau


def rapport(nom: str, resultats: dict[str, list[Constat]], reponses: dict[str, str]) -> str:
    total = Counter(c.etat for constats in resultats.values() for c in constats)
    n = sum(total.values())
    lignes = [
        f"# Rappel de la recherche — {nom}",
        "",
        f"{total[ENVOYE]} éléments attendus sur {n} sont dans les passages envoyés au LLM "
        f"({total[ENVOYE] / n:.0%})."
        if n
        else "Aucun élément à chercher.",
        "",
        "| État | Éléments |",
        "|---|---|",
        *(f"| {etat} | {total[etat]} |" for etat in ETATS if total[etat]),
        "",
        "| Question | Envoyés | Éléments non envoyés |",
        "|---|---|---|",
    ]
    for qid, constats in resultats.items():
        envoyes = sum(c.etat == ENVOYE for c in constats)
        manques = "<br>".join(
            f"« {c.element} » : {c.etat}"
            + (f" (rang {c.rang})" if c.rang else "")
            + (f", {c.lieu}" if c.lieu else "")
            for c in constats
            if c.etat != ENVOYE
        )
        lignes.append(f"| {qid} | {envoyes}/{len(constats)} | {manques or '—'} |")
    if reponses:
        t = croiser(resultats, reponses)
        lignes += [
            "",
            "Croisement avec les réponses :",
            "",
            "| | Dans la réponse | Pas dans la réponse |",
            "|---|---|---|",
            f"| Envoyé au LLM | {t[(True, True)]} | {t[(True, False)]} (reçu, pas utilisé) |",
            f"| Non envoyé | {t[(False, True)]} (outil, fiche ou autre formulation) "
            f"| {t[(False, False)]} (jamais reçu) |",
        ]
    return "\n".join(lignes) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("fichier", nargs="?", default=str(RACINE / "eval" / "preparation.yaml"))
    parser.add_argument("--ids", help="questions à mesurer, séparées par des virgules")
    parser.add_argument("--reponses", help="résultat JSON d'une éval, à croiser avec la mesure")
    args = parser.parse_args()

    questions = yaml.safe_load(Path(args.fichier).read_text())["questions"]
    if args.ids:
        ids = set(args.ids.split(","))
        questions = [q for q in questions if q["id"] in ids]
    reponses: dict[str, str] = {}
    if args.reponses:
        donnees = json.loads(Path(args.reponses).read_text())
        reponses = {r["id"]: r["reponse"] for r in donnees["resultats"]}

    texte = rapport(Path(args.fichier).name, mesurer(questions), reponses)
    print(texte)
    RESULTATS.mkdir(parents=True, exist_ok=True)
    sortie = RESULTATS / f"rappel-{Path(args.fichier).stem}.md"
    sortie.write_text(texte)
    print(f"Détail : {sortie.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
