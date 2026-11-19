"""Vérification d'une réponse par un second LLM, affirmation par affirmation (`VERIFICATEUR`).

L'indice des chiffres (`verification.py`) ne voit que les montants et les dates : il note 1,00
une réponse qui attribue « 64 salariés » à la mauvaise offre, et ne note pas une réponse sans
chiffre. Le vérificateur reçoit la réponse et les seuls extraits qu'elle cite, la découpe en
affirmations et dit, pour chacune, si les extraits la confirment, la contredisent ou n'en
disent rien.

- **Le code compte**, pas le LLM : l'indice est la part des affirmations confirmées.
- **Le code garde le dernier mot sur les chiffres** : une affirmation dont un montant ou une
  date n'est pas dans les extraits qu'elle cite ne peut pas être confirmée.
- **Il ne bloque jamais une réponse** : quota, délai, erreur du fournisseur ou JSON illisible,
  et la réponse garde l'indice des chiffres.
- **Un autre modèle que le rédacteur** (Gemini par défaut) : deux appels au même modèle font
  souvent les mêmes erreurs, et le quota de Groq reste à la rédaction.
"""

import json
import logging
import re
from typing import Literal

import httpx
from google.genai import errors as gemini_errors
from pydantic import BaseModel, ValidationError

from app.chat.schemas import Affirmation, Verification
from app.chat.verification import indice
from app.llm import LLMProvider
from app.ratelimit import QuotaExhausted
from app.retrieval.search import Hit

log = logging.getLogger(__name__)

CONSIGNE = """Tu vérifies la réponse d'un assistant documentaire d'administrateur judiciaire, \
contre les extraits de pièces qu'elle cite. Tu ne juges qu'avec ces extraits, jamais avec tes \
connaissances.

Découpe la réponse en affirmations factuelles courtes : un fait par affirmation (un montant, \
une date, une partie, un nombre, ou le lien entre deux éléments, comme « 64 salariés repris \
par l'offre améliorée »). Une ligne de tableau donne une affirmation par fait. Ignore les \
titres, les phrases d'introduction et les phrases qui disent ne pas trouver une information.

Pour chaque affirmation :
- « confirmee » : les extraits l'établissent, même avec d'autres mots ;
- « contredite » : un extrait dit autre chose (autre montant, autre date, autre partie, autre \
offre ou autre dossier, ou le contraire) ;
- « non_trouvee » : les extraits n'en disent rien.

Un total, une différence ou un calcul fait par l'assistant : « confirmee » seulement si le \
résultat figure dans un extrait ; sinon « non_trouvee ». Ne refais jamais le calcul toi-même.

« renvois » : les numéros [n] des extraits qui la concernent. « explication » : une phrase \
courte, seulement pour « contredite » ou « non_trouvee ».

Réponds seulement en JSON, sans Markdown :
{"affirmations": [{"texte": "...", "renvois": [1], "verdict": "confirmee", "explication": ""}]}"""


class _Lecture(BaseModel):
    """Ce que le vérificateur renvoie, avant le contrôle des chiffres par le code."""

    class _Affirmation(BaseModel):
        texte: str
        renvois: list[int] = []
        verdict: Literal["confirmee", "contredite", "non_trouvee"]
        explication: str = ""

    affirmations: list[_Affirmation]


def verifier(
    verificateur: LLMProvider,
    modele: str,
    reponse: str,
    extraits: list[Hit],
    renvois: dict[str, int],
) -> Verification | None:
    """Les affirmations de `reponse` jugées contre `extraits` (les extraits cités) ; None si la
    vérification n'a pas abouti. `renvois` : pièce → numéro [n] affiché dans la réponse."""
    par_renvoi: dict[int, list[str]] = {}
    for hit in extraits:
        if hit.document_id in renvois:
            par_renvoi.setdefault(renvois[hit.document_id], []).append(hit.text)
    if not par_renvoi:
        return None
    invite = "\n\n".join(
        [f"Réponse à vérifier :\n{reponse}"]
        + [
            f"[{n}] Extrait :\n{texte}"
            for n, textes in sorted(par_renvoi.items())
            for texte in textes
        ]
    )
    try:
        brut = verificateur.complete(CONSIGNE, invite)
        lecture = _Lecture.model_validate(json.loads(_json(brut)))
    except (QuotaExhausted, httpx.HTTPError, gemini_errors.APIError) as exc:
        log.warning("vérification impossible : %s", type(exc).__name__)
        return None
    except (ValueError, ValidationError):
        log.warning("vérification illisible : JSON attendu")
        return None

    affirmations = []
    tous = [t for textes in par_renvoi.values() for t in textes]
    for a in lecture.affirmations:
        valides = [n for n in a.renvois if n in par_renvoi]
        verdict, explication = a.verdict, a.explication
        cites = [t for n in valides for t in par_renvoi[n]] or tous
        if verdict == "confirmee" and (part := indice(a.texte, cites)) is not None and part < 1:
            verdict = "non_trouvee"
            explication = (
                "Un montant ou une date absent des extraits cités (contrôle des chiffres)."
            )
        affirmations.append(
            Affirmation(texte=a.texte, renvois=valides, verdict=verdict, explication=explication)
        )
    if not affirmations:
        return None
    appuyees = sum(a.verdict == "confirmee" for a in affirmations)
    return Verification(
        affirmations=affirmations, appuyees=appuyees, total=len(affirmations), modele=modele
    )


def _json(texte: str) -> str:
    """Le JSON de la réponse, sans bloc ``` autour."""
    texte = texte.strip()
    if texte.startswith("```"):
        texte = re.sub(r"^```(?:json)?\s*|\s*```$", "", texte)
    return texte
