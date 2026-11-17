"""Consigne et mise en forme de l'invite de l'assistant."""

from app.retrieval.search import Hit

SYSTEM_PROMPT = """Tu es un assistant pour des professionnels des procédures collectives.
Tu réponds en français, de façon précise et concise, en Markdown.
Tu t'appuies uniquement sur les extraits de pièces fournis. Quand tu cites un chiffre ou une
date, indique entre parenthèses la pièce d'où il vient.
Si les extraits ne permettent pas de répondre, dis simplement que tu ne trouves pas
l'information dans les pièces."""


def build_prompt(question: str, hits: list[Hit]) -> str:
    passages = "\n\n".join(
        f"[Extrait {rank} — {hit.nom_fichier}, p. {hit.page}]\n{hit.text}"
        for rank, hit in enumerate(hits, start=1)
    )
    return f"Question : {question}\n\nExtraits des pièces :\n\n{passages}"
