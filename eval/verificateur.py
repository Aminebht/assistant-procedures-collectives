"""Le second LLM vérificateur repère-t-il les erreurs, sans fausses alertes ?

    make verificateur [RESULTATS=eval/resultats/<éval>.json] [VERIF_ARGS="--ids A4,C14"]

Prend les réponses justes d'une éval (justesse 1, avec sources), retrouve leurs extraits cités
(la recherche de la réponse, `rechercher`, limitée aux pièces citées), puis les fait juger par le
vérificateur (`VERIFICATEUR`, Gemini par défaut ici) deux fois :

- telles quelles : une affirmation « contredite » est une fausse alerte ;
- avec une erreur glissée exprès : un montant changé, et pour une réponse qui donne deux offres,
  leurs nombres de salariés échangés. L'erreur est repérée si une affirmation qui la contient
  n'est pas confirmée.

Aucun appel à Groq ; un appel au vérificateur par réponse et par version. Tourne dans
l'environnement du ai-backend, comme `rappel.py`.
"""

import argparse
import json
import re
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]
_ESPACE = r"[ \u00a0\u202f]"  # espace, insécable, fine insécable (gpt-oss)
_MONTANT = re.compile(rf"\d{{1,3}}(?:{_ESPACE}\d{{3}})+(?:,\d+)?{_ESPACE}*(?:€|M{_ESPACE}*€)")


def avec_erreur(reponse: str) -> tuple[str, str] | None:
    """(réponse modifiée, valeur fausse) : le premier montant, premier chiffre changé."""
    m = _MONTANT.search(reponse)
    if not m:
        return None
    chiffre = int(m[0][0])
    faux = str((chiffre + 3) % 10 or 7) + m[0][1:]
    return reponse[: m.start()] + faux + reponse[m.end() :], faux


def avec_echange(reponse: str, a: str, b: str) -> tuple[str, str] | None:
    """(réponse où `a` et `b` sont échangés, valeur fausse) ; None si l'un manque."""
    if a not in reponse or b not in reponse:
        return None
    return reponse.replace(a, "\0").replace(b, a).replace("\0", b), b


def repere(verification, faux: str) -> bool:
    """L'erreur est repérée si une affirmation qui contient la valeur fausse n'est pas confirmée."""
    if verification is None:
        return False
    cle = re.sub(r"\D", "", faux)
    return any(
        a.verdict != "confirmee" and cle and cle in re.sub(r"\D", "", a.texte)
        for a in verification.affirmations
    )


def main() -> None:
    from app.chat.service import rechercher
    from app.chat.verificateur import verifier
    from app.chat.verificateurs import get_verificateur
    from app.embeddings import get_embedder

    from rappel import _contexte, _dossiers

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("resultats")
    parser.add_argument("--ids")
    args = parser.parse_args()

    verificateur = get_verificateur()
    if verificateur is None:
        raise SystemExit("VERIFICATEUR=aucun : rien à mesurer (make verificateur le règle)")
    questions = {
        q["id"]: q
        for q in yaml.safe_load((RACINE / "eval/preparation.yaml").read_text())["questions"]
    }
    resultats = json.loads(Path(args.resultats).read_text())["resultats"]
    ids = set(args.ids.split(",")) if args.ids else None
    dossiers = _dossiers(_contexte()[5])
    from run_eval import ETUDE_DU_DOSSIER

    etudes = {ETUDE_DU_DOSSIER[c]: e for c, (e, _) in dossiers.items()}
    embedder = get_embedder()
    manifeste = {
        m["cle"]: m["id"] for m in json.loads((RACINE / "corpus/manifest.json").read_text())
    }

    lignes, alertes, reperees, piegees = [], 0, 0, 0
    for r in resultats:
        q = questions.get(r["id"])
        if (
            not q
            or (ids and r["id"] not in ids)
            or not r["sources"]
            or r["scores"].get("justesse") != 1
        ):
            continue
        etude = etudes[q["utilisateur"]]
        dossier = dossiers[q["dossier"]][1] if q.get("dossier") else None
        hits = rechercher(etude, dossier, q["question"], embedder).hits
        # Les sources de la réponse, dans l'ordre de ses renvois [n] : leurs passages retrouvés.
        renvois = {manifeste[c]: n for n, c in enumerate(r["sources"], start=1) if c in manifeste}
        extraits = [h for h in hits if h.document_id in renvois]
        if not extraits:
            continue
        juste = verifier(*verificateur, r["reponse"], extraits, renvois)
        contredites = [
            a for a in (juste.affirmations if juste else []) if a.verdict == "contredite"
        ]
        alertes += bool(contredites)
        pieges = [p for p in [avec_erreur(r["reponse"])] if p]
        if r["id"] == "C14":
            pieges += [p for p in [avec_echange(r["reponse"], "41 salariés", "64 salariés")] if p]
        resultats_pieges = []
        for texte, faux in pieges:
            v = verifier(*verificateur, texte, extraits, renvois)
            ok = repere(v, faux)
            piegees += 1
            reperees += ok
            resultats_pieges.append(f"« {faux} » {'repérée' if ok else 'manquée'}")
        resume = f"{juste.appuyees}/{juste.total}" if juste else "échec"
        lignes.append(
            f"| {r['id']} | {resume} | {len(contredites)} | {' ; '.join(resultats_pieges) or '—'} |"
        )
        for a in contredites:
            lignes.append(f"|  | contredite : {a.texte[:80]} — {a.explication[:80]} | | |")

    print(f"Vérificateur : {verificateur[1]}\n")
    print("| Question | Réponse juste : appuyées | Fausses alertes | Erreur glissée |")
    print("|---|---|---|---|")
    print("\n".join(lignes))
    print(f"\nFausses alertes : {alertes} réponse(s) juste(s) avec une affirmation contredite.")
    print(f"Erreurs glissées repérées : {reperees} sur {piegees}.")


if __name__ == "__main__":
    main()
