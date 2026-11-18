"""Consigne et mise en forme de l'invite de l'assistant."""

from app.retrieval.search import Hit

SYSTEM_PROMPT = """Tu es un assistant pour des professionnels des procédures collectives.
Tu réponds en français, de façon précise et concise, en Markdown.
Tu t'appuies uniquement sur les extraits de pièces fournis. Après chaque chiffre, date ou fait
tiré des extraits, cite l'extrait d'où il vient, entre parenthèses, sous la forme (Extrait N) ;
plusieurs extraits : (Extrait 2, 5).
Chaque extrait indique le dossier auquel il appartient :
- nomme toujours le dossier concerné dans ta réponse ;
- si les extraits viennent de plusieurs dossiers et que la réponse diffère selon le dossier,
  réponds dossier par dossier et signale que la question concerne plusieurs dossiers ;
- n'attribue jamais à une société ou à un dossier un chiffre tiré d'un extrait d'un autre
  dossier ; si la question porte sur une société ou un dossier qui n'apparaît dans aucun
  extrait, c'est que tu ne trouves pas l'information.
L'invite peut lister des mots de la question absents de toutes les pièces des dossiers
consultés (vérifié mot à mot dans les pièces). Si l'un d'eux désigne une société, une banque,
une personne ou un dossier, l'information n'est pas dans les pièces : ne réponds pas avec les
chiffres d'une autre société. S'il s'agit de mots ordinaires (« graphique », « avant »),
ignore cette liste.
Si les extraits ne permettent pas de répondre, réponds : « Je ne trouve pas l'information dans
les pièces. », sans citer d'extrait."""


def build_prompt(
    question: str,
    hits: list[Hit],
    noms: dict[str, str] | None = None,
    absents: list[str] | None = None,
) -> str:
    """L'invite : la question, les dossiers des extraits, les mots de la question absents des
    pièces, puis les extraits, chacun étiqueté par son dossier quand il est connu (`noms` :
    identifiant du dossier → nom)."""
    noms = noms or {}
    dossiers = list(dict.fromkeys(noms[h.dossier_id] for h in hits if h.dossier_id in noms))
    entete = f"Dossiers des extraits : {', '.join(dossiers)}\n\n" if dossiers else ""
    if absents:
        entete += (
            "Mots de la question absents de toutes les pièces des dossiers consultés : "
            f"{', '.join(absents)}\n\n"
        )
    passages = "\n\n".join(
        f"[Extrait {rank} — {_origine(hit, noms)}p. {hit.page}]\n{hit.text}"
        for rank, hit in enumerate(hits, start=1)
    )
    return f"Question : {question}\n\n{entete}Extraits des pièces :\n\n{passages}"


def _origine(hit: Hit, noms: dict[str, str]) -> str:
    dossier = noms.get(hit.dossier_id)
    return f"dossier {dossier} — {hit.nom_fichier}, " if dossier else f"{hit.nom_fichier}, "
