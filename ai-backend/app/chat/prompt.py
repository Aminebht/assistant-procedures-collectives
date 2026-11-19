"""Consigne et mise en forme de l'invite de l'assistant."""

from app.retrieval.search import Hit
from app.tools.data import Dossier
from app.tools.metier import TYPE as DONNEES_STRUCTUREES
from app.tools.metier import TYPE_PLATEFORME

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
Certains extraits peuvent être des données structurées d'un dossier (baux et loyers en vigueur,
prêts, créances déclarées), calculées depuis les pièces. Un total calculé y est exact :
reprends-le plutôt que de refaire l'addition. Cite ces extraits comme les autres. Ces données
résument les pièces sans les remplacer : si un extrait de pièce donne un autre montant (état
du passif, avenant, déclaration complémentaire), donne les deux et signale l'écart.
L'invite donne aussi la fiche des dossiers consultés (débiteur, procédure, tribunal, dates),
tirée de la plateforme et non d'une pièce : pour une information qui en vient, écris
(fiche du dossier) à la place d'un extrait.
Si les extraits ne permettent pas de répondre, réponds : « Je ne trouve pas l'information dans
les pièces. », sans citer d'extrait."""


# Choix des outils, dans un appel à part et sans les extraits : devant des extraits qui semblent
# suffire, le modèle répondait seul (B9 : addition faite à la main, avenant oublié).
CONSIGNE_OUTILS = """Tu prépares la réponse d'un assistant pour des administrateurs judiciaires.
Des extraits de pièces seront fournis ensuite, mais ils sont partiels : ils peuvent omettre un
bail, un avenant, un prêt ou une créance. Les outils donnent les données complètes d'un dossier,
calculées depuis les pièces (totaux compris). Appelle les outils nécessaires quand la question
porte sur une liste, un tableau, un total ou une comparaison de baux, loyers, prêts ou créances.
Les outils creances_du_portefeuille, dossiers_du_portefeuille, declarations_hors_delai et
pieces_manquantes portent sur TOUS les dossiers de l'étude : choisis-les quand la question porte
sur l'ensemble du portefeuille (tous mes dossiers, chaque dossier, par dossier, quels dossiers,
un contrôle à faire partout), jamais pour une question sur une société précise.
N'appelle aucun outil pour une question sur un fait isolé (une date, un prix de cession, une
clause), sur un seul élément (la créance d'un créancier, un prêt, le loyer d'un lot : sa pièce
y répond, avec ses nuances) ou sur un sujet que les outils ne couvrent pas. Si aucun outil
n'est utile, réponds seulement « aucun »."""


CONSIGNE_BOUCLE = """Tu prépares la réponse d'un assistant pour des administrateurs judiciaires.
Tu ne rédiges pas la réponse : tu rassembles avec les outils les données qu'il faut. Une étape
suivante rédigera, avec les extraits d'une première recherche et ceux que tes outils renvoient.
Procède en plusieurs étapes quand la question en demande plusieurs : appelle un outil, lis son
résultat, puis appelle le suivant (par exemple total_creances pour trouver les dossiers d'un
créancier, puis calculer_delai pour chacun ; rechercher une pièce, puis lire_page).
- Délai de déclaration, date limite, jours écoulés : calculer_delai, jamais de calcul de tête.
- Total des créances d'un créancier : total_creances.
- Liste, tableau ou total de baux, prêts, créances d'un dossier : lister_baux, lister_prets,
  lister_creances.
- Comparer deux pièces (déclaration et état du passif, offre et compte rendu…) : rechercher
  chacune, par une requête précise.
- Date de publication au BODACC, procédure, ouverture : fiche_dossier.
Les outils creances_du_portefeuille, dossiers_du_portefeuille, declarations_hors_delai et
pieces_manquantes portent sur TOUS les dossiers de l'étude : seulement pour une question sur
l'ensemble du portefeuille.
N'appelle aucun outil pour un fait isolé qu'une pièce donne directement (une date, un prix de
cession, une clause). Quand tu as ce qu'il faut, ou si aucun outil n'est utile, réponds
seulement « fini »."""


def question_outils(question: str, dossiers: list[str], *, portefeuille: bool = False) -> str:
    consultes = ", ".join(dossiers) or "aucun"
    if portefeuille:
        return (
            f"Question : {question}\nPosée depuis l'accueil, sans dossier : elle peut porter sur "
            f"tout le portefeuille.\nDossiers retenus par la recherche : {consultes}"
        )
    return f"Question : {question}\nDossiers consultés : {consultes}"


PROCEDURES = {
    "sauvegarde": "sauvegarde",
    "sauvegarde_acceleree": "sauvegarde accélérée",
    "redressement_judiciaire": "redressement judiciaire",
    "liquidation_judiciaire": "liquidation judiciaire",
    "plan_de_cession": "plan de cession",
}


def fiche(dossier: Dossier) -> str:
    """La fiche d'un dossier, d'après la plateforme : ce que l'AJ sait sans ouvrir une pièce."""
    elements = [
        f"débiteur {dossier.debiteur}",
        f"procédure : {PROCEDURES.get(dossier.procedure, dossier.procedure)}",
        dossier.tribunal,
        f"ouverture le {dossier.date_ouverture:%d/%m/%Y}",
    ]
    if dossier.date_publication_bodacc:
        elements.append(f"publication au BODACC le {dossier.date_publication_bodacc:%d/%m/%Y}")
    elements.append(f"répertoire n° {dossier.numero_repertoire}")
    if dossier.siren:
        elements.append(f"SIREN {dossier.siren}")
    return f"- {dossier.nom} : " + " ; ".join(elements)


def build_prompt(
    question: str,
    hits: list[Hit],
    noms: dict[str, str] | None = None,
    absents: list[str] | None = None,
    fiches: list[Dossier] | None = None,
) -> str:
    """L'invite : la question, la fiche des dossiers consultés, les dossiers des extraits, les
    mots de la question absents des pièces, puis les extraits, chacun étiqueté par son dossier
    quand il est connu (`noms` : identifiant du dossier → nom)."""
    noms = noms or {}
    entete = ""
    if fiches:
        lignes = "\n".join(fiche(d) for d in fiches)
        entete += f"Fiche des dossiers consultés (plateforme, pas une pièce) :\n{lignes}\n\n"
    dossiers = list(dict.fromkeys(noms[h.dossier_id] for h in hits if h.dossier_id in noms))
    if dossiers:
        entete += f"Dossiers des extraits : {', '.join(dossiers)}\n\n"
    if absents:
        entete += (
            "Mots de la question absents de toutes les pièces des dossiers consultés : "
            f"{', '.join(absents)}\n\n"
        )
    passages = format_extraits(hits, noms)
    return f"Question : {question}\n\n{entete}Extraits des pièces :\n\n{passages}"


def format_extraits(hits: list[Hit], noms: dict[str, str], debut: int = 1) -> str:
    """Les extraits numérotés à partir de `debut` : ceux de la recherche dans l'invite, ceux
    d'un outil dans sa réponse, à la suite."""
    return "\n\n".join(
        f"[Extrait {rang} — {_origine(hit, noms)}]\n{hit.text}"
        for rang, hit in enumerate(hits, start=debut)
    )


def _origine(hit: Hit, noms: dict[str, str]) -> str:
    dossier = noms.get(hit.dossier_id)
    if hit.type_piece == DONNEES_STRUCTUREES:
        source = "données structurées, calculées depuis les pièces"
    elif hit.type_piece == TYPE_PLATEFORME:
        source = "données de la plateforme (pas une pièce)"
    else:
        source = f"{hit.nom_fichier}, p. {hit.page}"
    return f"dossier {dossier} — {source}" if dossier else source
