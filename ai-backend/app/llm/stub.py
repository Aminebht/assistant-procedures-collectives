"""Bouchon sans clé : permet de tout démarrer et de lancer `make eval` hors ligne.

Il ne raisonne pas. Il recopie le premier extrait du contexte fourni dans l'invite, ou
répond qu'il ne trouve rien quand le contexte est vide.
"""

import re

_FIRST_PASSAGE = re.compile(r"\[Extrait 1[^\]]*\]\n(.*?)(?:\n\[Extrait \d|\Z)", re.S)


class StubProvider:
    name = "stub"

    def complete(self, system: str, prompt: str) -> str:
        match = _FIRST_PASSAGE.search(prompt)
        if not match:
            return "Je ne trouve pas la réponse dans les pièces du dossier."
        passage = " ".join(match.group(1).split())
        header = "(Mode stub, sans LLM.) Extrait le plus proche de la question :"
        # Il recopie l'extrait 1 : il le cite, comme la consigne le demande au LLM.
        return f"{header}\n\n> {passage[:600]} (Extrait 1)"
