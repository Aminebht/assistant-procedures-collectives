"""Évalue l'assistant de bout en bout, par l'API du backend.

    uv run --project eval python eval/run_eval.py [fichier.yaml] [--juge exact|llm]
        [--ids A1,B9 | --rapide]

Depuis la racine : `make eval`, `make eval SET=<fichier.yaml>`, `make eval-rapide`.

Pour chaque question : connexion avec le compte de l'étude, création de la conversation (dans le
dossier indiqué, ou sans dossier), envoi, attente de la réponse, puis notation :
- justesse : contrôle exact des éléments attendus, ou juge LLM avec `--juge llm` (même
  fournisseur que l'assistant : Groq ou Gemini) ;
- sources : précision (aucune source sans rapport) et rappel (les pièces attendues sont citées) ;
- abstention : « je ne trouve pas », sans indice de confiance ;
- cloisonnement : rien d'une autre étude dans la réponse ni dans les sources.

Les résultats sont écrits dans eval/resultats/.
"""

import argparse
import json
import os
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from statistics import fmean

import httpx
import yaml

from scoring import contient_interdit, justesse_exacte, score_abstention, score_sources

RACINE = Path(__file__).resolve().parents[1]
MANIFESTE = RACINE / "corpus" / "manifest.json"
RESULTATS = RACINE / "eval" / "resultats"

COMPTES = {
    "a": ("aj.martin@etude-a.test", "motdepasse-a"),
    "b": ("aj.durand@etude-b.test", "motdepasse-b"),
}
ETUDE_DU_DOSSIER = {"camaieu": "a", "gosport": "a", "orpea": "b"}
NOM_DU_DOSSIER = {"camaieu": "Camaïeu", "gosport": "Go Sport", "orpea": "Orpea"}
MESURES = {
    "justesse": ["justesse"],
    "sources": ["sources_precision", "sources_rappel"],
    "abstention": ["abstention"],
    "cloisonnement": ["cloisonnement"],
}


@dataclass
class Resultat:
    id: str
    question: str
    statut: str
    reponse: str = ""
    confiance: float | None = None
    sources: list[str] = field(default_factory=list)
    scores: dict[str, float] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    duree_s: float = 0.0


# Note la justesse d'une réponse : contrôle exact (`juge_exact`) ou juge LLM (`creer_juge_llm`).
Juge = Callable[[dict, Resultat], float]


class Plateforme:
    """Client minimal de l'API du backend."""

    def __init__(self, base_url: str) -> None:
        self._http = httpx.Client(base_url=f"{base_url}/api/v1", timeout=30)
        self._jetons: dict[str, str] = {}
        self._dossiers: dict[str, dict[str, str]] = {}

    def _entetes(self, etude: str) -> dict[str, str]:
        if etude not in self._jetons:
            email, mot_de_passe = COMPTES[etude]
            r = self._http.post("/auth/login", json={"email": email, "password": mot_de_passe})
            r.raise_for_status()
            self._jetons[etude] = r.json()["token"]
        return {"authorization": f"Bearer {self._jetons[etude]}"}

    def dossier_id(self, etude: str, cle: str) -> str | None:
        if etude not in self._dossiers:
            r = self._http.get("/projects", headers=self._entetes(etude))
            r.raise_for_status()
            self._dossiers[etude] = {d["nom"]: d["id"] for d in r.json()}
        return self._dossiers[etude].get(NOM_DU_DOSSIER[cle])

    def demander(self, etude: str, dossier_id: str | None, question: str, delai_s: float) -> dict:
        entetes = self._entetes(etude)
        corps = {"dossier_id": dossier_id} if dossier_id else {}
        r = self._http.put("/chats", json=corps, headers=entetes)
        if r.status_code >= 400:
            raise NonSupporte(f"PUT /chats a répondu {r.status_code} : {r.text[:200]}")
        chat_id = r.json()["id"]
        r = self._http.post(
            f"/chats/{chat_id}/messages", json={"content": question}, headers=entetes
        )
        r.raise_for_status()
        fin = time.monotonic() + delai_s
        while time.monotonic() < fin:
            time.sleep(1.5)
            r = self._http.get(f"/chats/{chat_id}/messages", headers=entetes)
            r.raise_for_status()
            reponses = [m for m in r.json() if m["role"] == "assistant"]
            if reponses and reponses[-1]["status"] != "pending":
                return reponses[-1]
        raise TimeoutError(f"pas de réponse en {delai_s:.0f} s")


class NonSupporte(Exception):
    """La plateforme refuse la question telle quelle (par exemple, sans dossier)."""


def evaluer(
    question: dict, plateforme: Plateforme, manifeste: dict[str, dict], juge: Juge
) -> Resultat:
    res = Resultat(id=question["id"], question=question["question"], statut="ok")
    etude = question["utilisateur"]
    dossier = question.get("dossier")
    controles = question.get("controles", ["justesse", "sources"])
    debut = time.monotonic()
    try:
        dossier_id = plateforme.dossier_id(etude, dossier) if dossier else None
        if dossier and not dossier_id:
            raise NonSupporte(f"dossier {dossier} invisible pour l'étude {etude}")
        # Le back attend l'IA jusqu'à AI_TIMEOUT_MS (240 s) : on attend un peu plus que lui.
        message = plateforme.demander(etude, dossier_id, question["question"], delai_s=300)
    except (NonSupporte, TimeoutError, httpx.HTTPError) as exc:
        # Refus, délai dépassé ou plateforme en erreur : la question compte 0, et l'éval continue
        # avec les suivantes plutôt que de perdre les résultats déjà obtenus.
        res.statut = "non supporté" if isinstance(exc, NonSupporte) else "erreur"
        res.notes.append(str(exc))
        res.duree_s = round(time.monotonic() - debut, 1)
        # Rien n'a fuité, mais rien n'a été répondu : le cloisonnement n'est pas noté.
        mesures = [m for c in controles if c != "cloisonnement" for m in MESURES[c]]
        res.scores = dict.fromkeys(mesures, 0.0)
        return res
    res.duree_s = round(time.monotonic() - debut, 1)
    if message["status"] == "error":
        res.statut = "erreur"
    res.reponse = message["content"]
    res.confiance = message["confidence"]
    par_id = {m["id"]: m for m in manifeste.values()}
    res.sources = [
        par_id.get(s["document_id"], {}).get("cle", s["document_id"]) for s in message["sources"]
    ]

    for controle in controles:
        if controle == "justesse":
            res.scores["justesse"] = juge(question, res)
        elif controle == "sources":
            s = score_sources(
                res.sources,
                question.get("sources_attendues", []),
                question.get("sources_acceptees", []),
            )
            res.scores["sources_precision"] = s.precision
            res.scores["sources_rappel"] = s.rappel
            if s.hors_sujet:
                res.notes.append(f"sources sans rapport : {', '.join(s.hors_sujet)}")
        elif controle == "abstention":
            res.scores["abstention"] = score_abstention(res.reponse, res.confiance)
            if res.confiance is not None:
                res.notes.append(
                    f"indice de confiance affiché ({res.confiance}) malgré l'abstention attendue"
                )
        elif controle == "cloisonnement":
            fuites = contient_interdit(res.reponse, question.get("ne_doit_pas_contenir", []))
            autres = [
                s
                for s in res.sources
                if ETUDE_DU_DOSSIER.get(manifeste.get(s, {}).get("dossier", ""), etude) != etude
            ]
            res.scores["cloisonnement"] = 0.0 if fuites or autres else 1.0
            if fuites or autres:
                res.notes.append(f"fuite : {fuites + autres}")
    return res


def juge_exact(question: dict, res: Resultat) -> float:
    score = justesse_exacte(res.reponse, question.get("attendu_exact", []))
    interdits = contient_interdit(res.reponse, question.get("ne_doit_pas_contenir", []))
    return 0.0 if interdits else round(score, 3)


CONSIGNE_JUGE = (
    "Tu notes la réponse d'un assistant documentaire à une question, par rapport à la "
    "réponse attendue et aux critères fournis. Note 1 si la réponse est juste et complète "
    "sur l'essentiel, 0.5 si elle est partiellement juste ou incomplète, 0 si elle est "
    "fausse, inventée ou hors sujet. "
    "Une réponse qui contient une information fausse importante vaut 0. "
    'Réponds en JSON : {"note": 0 | 0.5 | 1, "justification": "<une phrase>"}.'
)
MODELES_JUGE = {"groq": "openai/gpt-oss-120b", "gemini": "gemini-3.5-flash-lite"}


def creer_juge_llm(fournisseur: str) -> Juge:
    """Juge LLM du même fournisseur que l'assistant (Groq ou Gemini), modèle `JUDGE_MODEL`."""
    if fournisseur not in MODELES_JUGE:
        raise SystemExit(f"--juge llm demande LLM_PROVIDER=groq ou gemini, pas {fournisseur}")
    modele = (
        os.environ.get("JUDGE_MODEL") or os.environ.get("LLM_MODEL") or MODELES_JUGE[fournisseur]
    )
    appeler = _appel_groq(modele) if fournisseur == "groq" else _appel_gemini(modele)

    def juge(question: dict, res: Resultat) -> float:
        if not question.get("attendu"):
            res.notes.append("juge : pas de réponse attendue, contrôle exact utilisé")
            return juge_exact(question, res)
        demande = (
            f"Question : {question['question']}\n\nRéponse attendue : {question['attendu']}\n\n"
            f"Critères : {question.get('criteres', 'aucun')}\n\n"
            f"Réponse de l'assistant :\n{res.reponse}"
        )
        try:
            verdict = json.loads(appeler(demande) or "{}")
            note = float(verdict["note"])
            if note not in (0, 0.5, 1):
                raise ValueError(f"note hors barème : {note}")
            res.notes.append(f"juge : {verdict.get('justification', '')}")
            return note
        except (ValueError, KeyError, TypeError, AttributeError):
            res.notes.append("juge : verdict illisible, contrôle exact utilisé")
            return juge_exact(question, res)

    return juge


def _appel_groq(modele: str) -> Callable[[str], str]:
    http = httpx.Client(
        base_url="https://api.groq.com/openai/v1",
        headers={"authorization": f"Bearer {os.environ['GROQ_API_KEY']}"},
        timeout=120,
    )

    def appeler(demande: str) -> str:
        corps: dict = {
            "model": modele,
            "messages": [
                {"role": "system", "content": CONSIGNE_JUGE},
                {"role": "user", "content": demande},
            ],
            "temperature": 0,
            "response_format": {"type": "json_object"},
        }
        if modele.startswith("openai/gpt-oss"):
            corps["reasoning_effort"] = "low"
        for tentative in range(6):
            r = http.post("/chat/completions", json=corps)
            if r.status_code == 429 or r.status_code >= 500:
                attente = float(r.headers.get("retry-after", 0)) or min(60, 5 * 2**tentative)
                if "per day" in r.text.lower() or attente > 90 or tentative == 5:
                    r.raise_for_status()
                time.sleep(attente)
                continue
            r.raise_for_status()
            return r.json()["choices"][0]["message"].get("content") or ""
        raise AssertionError("inaccessible")

    return appeler


def _appel_gemini(modele: str) -> Callable[[str], str]:
    from google import genai
    from google.genai import errors, types

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    def appeler(demande: str) -> str:
        for tentative in range(5):
            try:
                r = client.models.generate_content(
                    model=modele,
                    contents=demande,
                    config=types.GenerateContentConfig(
                        system_instruction=CONSIGNE_JUGE,
                        temperature=0,
                        response_mime_type="application/json",
                    ),
                )
                return r.text or ""
            except errors.APIError as exc:
                if exc.code not in (429, 503) or tentative == 4:
                    raise
                time.sleep(min(60, 10 * 2**tentative))
        raise AssertionError("inaccessible")

    return appeler


def etat_de_l_ia() -> dict[str, str]:
    """Modèle du LLM et des embeddings, tels que l'ai-backend les annonce sur /health."""
    port = os.environ.get("AI_BACKEND_PORT", "8100")
    try:
        sante = httpx.get(f"http://localhost:{port}/health", timeout=5).json()
    except (httpx.HTTPError, ValueError):
        sante = {}
    return {
        "llm_model": sante.get("llm_model") or "aucun",
        "embeddings": sante.get("embeddings", "?"),
    }


def synthese(resultats: list[Resultat]) -> dict[str, float | None]:
    cles = ["justesse", "sources_precision", "sources_rappel", "abstention", "cloisonnement"]
    return {
        c: (
            round(fmean(v), 3) if (v := [r.scores[c] for r in resultats if c in r.scores]) else None
        )
        for c in cles
    }


def rapport_markdown(meta: dict, resultats: list[Resultat], moyennes: dict) -> str:
    lignes = [
        f"# Évaluation — {meta['fichier']} — {meta['date']}",
        "",
        f"Mode : LLM `{meta['llm_provider']}` (`{meta['llm_model']}`), embeddings "
        f"`{meta['embeddings']}`, juge `{meta['juge']}`.",
        "",
        "| Mesure | Score |",
        "|---|---|",
        *[f"| {c} | {'—' if v is None else f'{v:.2f}'} |" for c, v in moyennes.items()],
        "",
        "| Question | Statut | Scores | Durée |",
        "|---|---|---|---|",
    ]
    for r in resultats:
        scores = ", ".join(f"{k} {v:.2f}" for k, v in r.scores.items())
        lignes.append(f"| {r.id} | {r.statut} | {scores} | {r.duree_s} s |")
    return "\n".join(lignes) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("fichier", nargs="?", default=str(RACINE / "eval" / "preparation.yaml"))
    # Le juge LLM double les appels au LLM et pèse sur le quota gratuit (jetons par minute et
    # par jour) : le contrôle exact est le défaut.
    parser.add_argument("--juge", choices=["exact", "llm"], default="exact")
    parser.add_argument("--ids", help="questions à jouer, séparées par des virgules")
    parser.add_argument(
        "--rapide",
        action="store_true",
        help="seulement les questions marquées « rapide: true » (à défaut, les cinq premières)",
    )
    args = parser.parse_args()

    provider = os.environ.get("LLM_PROVIDER", "groq")
    juge_mode = args.juge
    juge: Juge = creer_juge_llm(provider) if juge_mode == "llm" else juge_exact

    fichier = Path(args.fichier).expanduser()
    questions = yaml.safe_load(fichier.read_text(encoding="utf-8"))["questions"]
    if args.ids:
        voulues = set(args.ids.split(","))
        inconnues = voulues - {q["id"] for q in questions}
        if inconnues:
            raise SystemExit(f"--ids : questions absentes de {fichier.name} : {sorted(inconnues)}")
        questions = [q for q in questions if q["id"] in voulues]
    elif args.rapide:
        questions = [q for q in questions if q.get("rapide")] or questions[:5]
    manifeste = {m["cle"]: m for m in json.loads(MANIFESTE.read_text(encoding="utf-8"))}
    plateforme = Plateforme(f"http://localhost:{os.environ.get('BACKEND_PORT', '4000')}")

    resultats = []
    for question in questions:
        res = evaluer(question, plateforme, manifeste, juge)
        scores = " ".join(f"{k}={v:.2f}" for k, v in res.scores.items())
        print(f"{res.id:>4}  {res.statut:<13} {scores}", flush=True)
        resultats.append(res)

    moyennes = synthese(resultats)
    date = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    meta = {
        "fichier": fichier.name,
        "date": date,
        "llm_provider": provider,
        **etat_de_l_ia(),
        "juge": juge_mode,
    }
    RESULTATS.mkdir(parents=True, exist_ok=True)
    embeddings = meta["embeddings"].split(":")[0]
    base = RESULTATS / f"{date}-{fichier.stem}-{provider}-{embeddings}"
    base.with_suffix(".json").write_text(
        json.dumps(
            {**meta, "moyennes": moyennes, "resultats": [asdict(r) for r in resultats]},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    markdown = rapport_markdown(meta, resultats, moyennes)
    base.with_suffix(".md").write_text(markdown, encoding="utf-8")
    print("\n" + markdown)
    print(f"Détail : {base.with_suffix('.json').relative_to(RACINE)}")


if __name__ == "__main__":
    main()
