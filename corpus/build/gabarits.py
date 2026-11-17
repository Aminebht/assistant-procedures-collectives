"""Gabarits HTML des pièces récurrentes : baux, avenants, prêts, déclarations, annonces."""

from datetime import date
from decimal import Decimal

from modele import Avenant, Bail, Creance, Echeance, Pret, eur, jma, long

AVERTISSEMENT = (
    '<p class="petit">Pièce établie pour un projet de démonstration. Les parties, montants et dates qui ne '
    "figurent pas dans la liste des sources publiques sont fictifs.</p>"
)


def tableau(entetes: list[str], lignes: list[list[str]], numeriques: set[int] | None = None) -> str:
    numeriques = numeriques or set()
    th = "".join(f"<th>{e}</th>" for e in entetes)
    corps = "".join(
        "<tr>"
        + "".join(f'<td class="n">{c}</td>' if i in numeriques else f"<td>{c}</td>" for i, c in enumerate(ligne))
        + "</tr>"
        for ligne in lignes
    )
    return f"<table><tr>{th}</tr>{corps}</table>"


def annonce_bodacc(
    *,
    titre: str,
    tribunal: str,
    debiteur: str,
    siren: str,
    adresse: str,
    jugement: str,
    date_jugement: date,
    date_publication: date,
    details: list[str],
    sources: list[str],
) -> str:
    lignes = "".join(f"<p>{d}</p>" for d in details)
    liste_sources = "".join(f"<p class='petit'>{s}</p>" for s in sources)
    return f"""
<p class="entete">Reconstitution d'une annonce du Bulletin officiel des annonces civiles et commerciales
(BODACC), établie à partir des sources publiques citées en bas de pièce.</p>
<h1>{titre}</h1>
<table>
<tr><td>Catégorie</td><td>Procédures collectives</td></tr>
<tr><td>Date de publication au BODACC</td><td>{jma(date_publication)}</td></tr>
<tr><td>Tribunal</td><td>{tribunal}</td></tr>
<tr><td>Dénomination</td><td>{debiteur}</td></tr>
<tr><td>Numéro d'immatriculation (SIREN)</td><td>{siren}</td></tr>
<tr><td>Adresse du siège</td><td>{adresse}</td></tr>
<tr><td>Nature du jugement</td><td>{jugement}</td></tr>
<tr><td>Date du jugement</td><td>{jma(date_jugement)}</td></tr>
</table>
{lignes}
<p>Les noms des organes de la procédure ne sont pas reproduits dans cette pièce.</p>
<h3>Sources publiques</h3>
{liste_sources}
"""


def bail_html(bail: Bail, *, numero: str, ville: str, surface: int, destination: str, signe_le: date,
              duree_ans: int = 9, depot_mois: int = 3, sous_location_detail: str | None = None,
              nature_surface: str = "de vente") -> str:
    trimestriel = bail.loyer / 4
    if bail.sous_locataire:
        clause = (
            f"<p>Le bailleur autorise la sous-location d'une partie des "
            f"locaux à <b>{bail.sous_locataire}</b>, sous-locataire, {sous_location_detail}. "
            f"Le preneur reste seul tenu envers le bailleur du paiement du loyer et des charges.</p>"
        )
    else:
        clause = (
            "<p>Toute sous-location, totale ou partielle, est interdite sans l'accord écrit du "
            "bailleur. À la date de signature, les locaux ne font l'objet d'aucune sous-location.</p>"
        )
    return f"""
<p class="entete">Bail n° {numero} — lot {bail.lot}</p>
<h1>Bail commercial — lot n° {bail.lot} ({ville})</h1>
<p>ENTRE LES SOUSSIGNÉS :</p>
<p><b>{bail.bailleur}</b>, ci-après « le bailleur »,</p>
<p>ET <b>{bail.preneur}</b>, ci-après « le preneur »,</p>
<p>IL A ÉTÉ CONVENU un bail commercial soumis aux articles L. 145-1 et suivants du code de commerce,
aux conditions suivantes.</p>
<h2>Article 1 — Désignation</h2>
<p>Le lot n° {bail.lot}, situé {bail.adresse}, d'une surface {nature_surface} d'environ {surface} m², avec ses réserves.</p>
<h2>Article 2 — Destination</h2>
<p>Les locaux sont destinés exclusivement à l'activité suivante : {destination}.</p>
<h2>Article 3 — Durée</h2>
<p>Le bail est consenti pour une durée de {duree_ans} années entières et consécutives à compter du
{long(bail.date_effet)}.</p>
<h2>Article 4 — Loyer</h2>
<p>Le bail est consenti moyennant un loyer annuel hors taxes et hors charges de
<b>{eur(bail.loyer)}</b>, payable par trimestre et d'avance, soit {eur(trimestriel)} HT par trimestre.
Le loyer est indexé chaque année sur l'indice des loyers commerciaux (ILC).</p>
<h2>Article 5 — Dépôt de garantie</h2>
<p>Le preneur verse un dépôt de garantie égal à {depot_mois} mois de loyer hors taxes, soit
{eur(bail.loyer * depot_mois / 12)}.</p>
<h2>Article 6 — Charges et impôts</h2>
<p>Le preneur rembourse au bailleur sa quote-part des charges communes, de la taxe foncière et de la taxe
sur les bureaux, selon l'état récapitulatif annexé.</p>
<h2>Article 7 — Entretien et travaux</h2>
<p>Le preneur entretient les locaux en bon état de réparations locatives. Les grosses réparations au
sens de l'article 606 du code civil restent à la charge du bailleur.</p>
<h2>Article 8 — Cession et sous-location</h2>
{clause}
<h2>Article 9 — Clause résolutoire</h2>
<p>À défaut de paiement d'un seul terme de loyer à son échéance, et un mois après un commandement de
payer resté infructueux, le bail sera résilié de plein droit, sous réserve des dispositions d'ordre
public applicables en cas de procédure collective.</p>
<p>Fait à {ville}, le {jma(signe_le)}, en deux exemplaires.</p>
{AVERTISSEMENT}
"""


def avenant_html(avenant: Avenant, *, bail: Bail, numero_bail: str, signe_le: date, motif: str) -> str:
    return f"""
<p class="entete">Avenant n° 1 au bail n° {numero_bail} — lot {avenant.lot}</p>
<h1>Avenant n° 1 au bail commercial du lot n° {avenant.lot}</h1>
<p>ENTRE <b>{bail.bailleur}</b>, le bailleur, ET <b>{bail.preneur}</b>, le preneur.</p>
<h2>Exposé</h2>
<p>Par bail du {long(bail.date_effet)}, le bailleur a donné à bail au preneur le lot n° {avenant.lot},
situé {bail.adresse}, moyennant un loyer annuel de {eur(avenant.ancien)} hors taxes et hors charges.
{motif}</p>
<h2>Article 1 — Modification du loyer</h2>
<p>À compter du {long(avenant.date_effet)}, le loyer annuel hors taxes et hors charges est ramené de
{eur(avenant.ancien)} à <b>{eur(avenant.nouveau)}</b>, soit {eur(avenant.nouveau / 4)} HT par trimestre.</p>
<h2>Article 2 — Autres clauses</h2>
<p>Toutes les autres clauses du bail demeurent inchangées.</p>
<p>Fait le {jma(signe_le)}, en deux exemplaires.</p>
{AVERTISSEMENT}
"""


def pret_html(pret: Pret, *, emprunteur: str, numero: str, objet: str, garanties: str, signe_le: date) -> str:
    premiere = pret.tableau[0]
    return f"""
<p class="entete">Contrat de prêt n° {numero}</p>
<h1>Contrat de prêt professionnel n° {numero}</h1>
<p>ENTRE <b>{pret.banque}</b>, ci-après « la banque », ET <b>{emprunteur}</b>, ci-après « l'emprunteur ».</p>
<h2>Article 1 — Objet</h2>
<p>{objet}</p>
<h2>Article 2 — Montant et durée</h2>
<p>La banque consent à l'emprunteur un prêt d'un montant en principal de <b>{eur(pret.montant)}</b>,
d'une durée de <b>{pret.duree_mois} mois</b>, à compter du {long(pret.debut)}. La dernière échéance
tombe le {long(pret.fin)}.</p>
<h2>Article 3 — Taux</h2>
<p>Le prêt porte intérêt au taux fixe de {str(pret.taux).replace('.', ',')} % l'an.</p>
<h2>Article 4 — Remboursement</h2>
<p>Le prêt est remboursable en {len(pret.tableau)} échéances {pret.periodicite}s constantes de
<b>{eur(premiere.echeance)}</b> chacune, intérêts compris, la première le {long(premiere.date)}.
Le tableau d'amortissement est remis à l'emprunteur séparément.</p>
<h2>Article 5 — Garanties</h2>
<p>{garanties}</p>
<h2>Article 6 — Exigibilité anticipée</h2>
<p>La banque pourra prononcer l'exigibilité anticipée du prêt en cas de défaut de paiement d'une
échéance, sous réserve des dispositions d'ordre public du livre VI du code de commerce.</p>
<p>Fait le {jma(signe_le)}.</p>
{AVERTISSEMENT}
"""


def amortissement_html(pret: Pret, *, numero: str, lignes: list[Echeance]) -> str:
    rangees = [
        [str(e.numero), jma(e.date), eur(e.echeance, True), eur(e.interets), eur(e.capital), eur(e.restant_du)]
        for e in lignes
    ]
    total_interets = sum((e.interets for e in pret.tableau), Decimal(0))
    return f"""
<h2>{pret.banque} — tableau d'amortissement du prêt n° {numero}</h2>
<p>Capital : {eur(pret.montant)} — taux fixe {str(pret.taux).replace('.', ',')} % — {len(pret.tableau)}
échéances {pret.periodicite}s</p>
{tableau(["N°", "Date", "Échéance", "Intérêts", "Capital", "Restant dû"], rangees, {2, 3, 4, 5})}
<p>Total des intérêts sur la durée du prêt : {eur(total_interets)}</p>
"""


def declaration_html(
    creance: Creance,
    *,
    debiteur: str,
    procedure: str,
    tribunal: str,
    date_jugement: date,
    adresse_creancier: str,
    detail: list[tuple[str, Decimal]],
    observations: str,
    titre: str = "Déclaration de créance",
) -> str:
    lignes = [[libelle, eur(montant)] for libelle, montant in detail]
    lignes.append(["<b>Total déclaré</b>", f"<b>{eur(creance.montant)}</b>"])
    nature = {
        "privilegiee": "à titre privilégié",
        "chirographaire": "à titre chirographaire",
        "nantie": "à titre privilégié (créance assortie d'un nantissement)",
    }[creance.nature]
    return f"""
<h1>{titre}</h1>
<p class="entete">Articles L. 622-24 et R. 622-23 du code de commerce</p>
<p><b>Créancier :</b> {creance.creancier}, {adresse_creancier}.</p>
<p><b>Débiteur :</b> {debiteur}, en {procedure} par jugement du {tribunal} du {jma(date_jugement)}.</p>
<p>Le créancier déclare entre les mains du mandataire judiciaire sa créance, {nature}, pour un montant
total de <b>{eur(creance.montant)}</b>, détaillé comme suit :</p>
{tableau(["Nature", "Montant"], lignes, {1})}
<p>{observations}</p>
<p>Fait le {jma(creance.date_declaration)}, pour le créancier.</p>
{AVERTISSEMENT}
"""
