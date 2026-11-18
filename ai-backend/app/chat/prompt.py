"""Consigne et mise en forme de l'invite de l'assistant."""

from app.retrieval.search import Hit

SYSTEM_PROMPT = """Tu es un assistant pour des professionnels des procédures collectives.
Tu réponds en français, de façon précise et concise, en Markdown.
Tu t'appuies uniquement sur les extraits de pièces fournis. Quand tu cites un chiffre ou une
date, indique entre parenthèses la pièce d'où il vient.
Si les extraits ne permettent pas de répondre, dis simplement que tu ne trouves pas
l'information dans les pièces."""


def build_prompt(question: str, hits: list[Hit], noms: dict[str, str] | None = None) -> str:
    """L'invite : la question, puis les extraits, chacun étiqueté par son dossier quand il est
    connu (`noms` : identifiant du dossier → nom)."""
    noms = noms or {}
    passages = "\n\n".join(
        f"[Extrait {rank} — {_origine(hit, noms)}p. {hit.page}]\n{hit.text}"
        for rank, hit in enumerate(hits, start=1)
    )
    return f"Question : {question}\n\nExtraits des pièces :\n\n{passages}"


def _origine(hit: Hit, noms: dict[str, str]) -> str:
    dossier = noms.get(hit.dossier_id)
    return f"dossier {dossier} — {hit.nom_fichier}, " if dossier else f"{hit.nom_fichier}, "
