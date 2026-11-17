"""Dossier Orpea (étude B) : sauvegarde accélérée de 2023.

Faits publics : voir corpus/SOURCES.md. Les baux d'établissements, prêts, déclaration, état du passif
et compte rendu sont fictifs et portent le filigrane.
"""

from datetime import date
from decimal import Decimal as D

from gabarits import (
    AVERTISSEMENT,
    amortissement_html,
    annonce_bodacc,
    bail_html,
    declaration_html,
    pret_html,
    tableau,
)
from modele import Bail, Creance, Dossier, Piece, Pret, cents, eur, jma, restant_du_au
from rendu import scan_image

DOSSIER = Dossier(
    cle="orpea",
    etude="b",
    nom="Orpea",
    debiteur="ORPEA SA",
    siren="401 251 566",
    procedure="sauvegarde_acceleree",
    tribunal="Tribunal de commerce spécialisé de Nanterre",
    date_ouverture=date(2023, 3, 24),
    date_publication_bodacc=date(2023, 4, 4),
    numero_repertoire="2023-SA-0019",
    rangements=("Procédure", "Immobilier", "Financements", "Passif", "Réunions"),
)

TRIBUNAL = "tribunal de commerce spécialisé de Nanterre"
DEBITEUR = "ORPEA SA, dont le siège est à Puteaux (Hauts-de-Seine)"

SRC_BODACC_SA = "BODACC, annonce publiée le 04/04/2023 (ORPEA, SIREN 401 251 566) — bodacc.fr"
SRC_BODACC_PLAN = "BODACC, annonce publiée le 03/08/2023 (ORPEA, arrêté du plan) — bodacc.fr"
SRC_TRADINGSAT_SA = "https://www.tradingsat.com/emeis-ex-orpea-FR001400NLM4/actualites/emeis-ex-orpea-place-en-procedure-de-sauvegarde-acceleree-orpea-chute-en-bourse-1062399.html"
SRC_TRADINGSAT_PLAN = "https://www.tradingsat.com/emeis-ex-orpea-FR001400NLM4/actualites/emeis-ex-orpea-actionnaires-minoritaires-et-creanciers-deboutes-par-la-justice-qui-valide-le-plan-de-sauvegarde-d-orpea-1078287.html"
SRC_EASYBOURSE = "https://www.easybourse.com/international/news/1464149/orpea-tribunal-commerce-nanterre-valide-plan-sauvegarde-acceleree.html"
SRC_TRADINGSAT_VOTE = "https://www.tradingsat.com/emeis-ex-orpea-FR001400NLM4/actualites/emeis-ex-orpea-orpea-le-plan-de-sauvegarde-approuve-par-une-majorite-des-parties-1074951.html"
SRC_TRADINGSAT_VOTE_2 = "https://www.tradingsat.com/emeis-ex-orpea-FR001400NLM4/actualites/emeis-ex-orpea-la-restructuration-d-orpea-votee-tant-bien-que-mal-l-action-plonge-1075001.html"
SRC_QDM_CDC = "https://www.lequotidiendumedecin.fr/actus-medicales/politique-de-sante/la-caisse-des-depots-va-prendre-le-controle-dorpea-au-bord-de-la-faillite-apres-les-accusations-de"
SRC_TRADINGSAT_CONCIL = "https://www.tradingsat.com/emeis-ex-orpea-FR001400NLM4/actualites/emeis-ex-orpea-la-justice-valide-la-conciliation-d-orpea-avec-ses-banques-pour-sa-restructuration-financiere-1022941.html"
SRC_QDM_CONCIL = "https://www.lequotidiendumedecin.fr/actus-medicales/politique-de-sante/trop-endette-le-groupe-dehpad-prives-orpea-se-place-sous-protection-judiciaire"
SRC_MSI_CONCIL = "https://www.mysweetimmo.com/2022/10/28/ehpad-trop-endette-orpea-se-place-sous-protection-judiciaire/"
SRC_RTBF_EMEIS = "https://www.rtbf.be/article/le-groupe-d-ehpad-prives-orpea-change-de-nom-pour-emeis-deux-ans-apres-le-scandale-11346977"
SRC_TRADINGSAT_EMEIS = "https://www.tradingsat.com/emeis-ex-orpea-FR001400NLM4/actualites/emeis-ex-orpea-orpea-le-changement-de-nom-salue-par-un-rebond-en-bourse-1110659.html"

SEQUANA = "Banque Sequana"
ATLANTIQUE = "Caisse Atlantique de Crédit"
PRET_SEQUANA = Pret(SEQUANA, D("85000000"), D("3.25"), 84, date(2019, 6, 30), 3)
PRET_ATLANTIQUE = Pret(ATLANTIQUE, D("40000000"), D("2.90"), 60, date(2021, 1, 15), 1)

SANTE_OUEST = "SCI Santé Patrimoine Ouest"
PRENEUR = "ORPEA SA"
BAUX = {
    "101": Bail("101", "Résidence Les Tilleuls, 18 avenue Paul-Doumer, 92500 Rueil-Malmaison", SANTE_OUEST, PRENEUR,
                "Clinique de Soins de Suite Les Tilleuls SAS", D("1240000"), date(2015, 1, 1)),
    "102": Bail("102", "Résidence Le Clos Fleuri, 7 rue Pierre-Corneille, 69006 Lyon", "Foncière Médicis Santé SA", PRENEUR,
                None, D("965000"), date(2016, 7, 1)),
    "103": Bail("103", "Résidence Les Vignes, 52 cours de Verdun, 33000 Bordeaux", SANTE_OUEST, PRENEUR,
                "Restauration Collective Atlantique SAS", D("1080000"), date(2017, 4, 1)),
    "104": Bail("104", "Résidence Bellevue, 3 boulevard de Cimiez, 06000 Nice", "OPCI Silver Immo", PRENEUR,
                None, D("1410000"), date(2018, 10, 1)),
}


def creance_sequana() -> tuple[D, D, D]:
    """Capital restant dû au jugement d'ouverture et intérêts courus depuis la dernière échéance."""
    crd, derniere = restant_du_au(PRET_SEQUANA.tableau, DOSSIER.date_ouverture, PRET_SEQUANA.montant)
    assert derniere is not None
    jours = (DOSSIER.date_ouverture - derniere.date).days
    interets = cents(crd * PRET_SEQUANA.taux / 100 * jours / 360)
    return crd, interets, crd + interets


# Écart volontaire : l'état du passif retient 2 M€ de moins que la déclaration de la banque.
ECART_SEQUANA = D("2000000.00")


def pieces() -> list[Piece]:
    d = DOSSIER
    out: list[Piece] = []

    out.append(Piece(
        "orpea/bodacc-sa", d.cle, "Procédure", "BODACC – ouverture de la sauvegarde accélérée (04-04-2023).pdf",
        "orpea/procedure/bodacc-ouverture-sauvegarde-acceleree.pdf", "annonce_bodacc",
        annonce_bodacc(
            titre="Annonce BODACC — jugement d'ouverture d'une procédure de sauvegarde accélérée",
            tribunal="Tribunal de commerce spécialisé de Nanterre", debiteur="ORPEA", siren="401 251 566",
            adresse="Puteaux (Hauts-de-Seine)", jugement="Jugement d'ouverture d'une procédure de sauvegarde accélérée",
            date_jugement=date(2023, 3, 24), date_publication=date(2023, 4, 4),
            details=[
                "Période d'observation de deux mois, renouvelable. La procédure fait suite à une procédure de "
                "conciliation ouverte le 25 octobre 2022.",
                "Les créanciers sont invités à déclarer leurs créances entre les mains des mandataires judiciaires "
                "dans les deux mois de la publication au BODACC.",
            ],
            sources=[SRC_BODACC_SA, SRC_TRADINGSAT_SA],
        ),
        source="Faits publics : " + SRC_BODACC_SA,
    ))

    out.append(Piece(
        "orpea/bodacc-plan", d.cle, "Procédure", "BODACC – jugement arrêtant le plan de sauvegarde accélérée (03-08-2023).pdf",
        "orpea/procedure/bodacc-arrete-du-plan.pdf", "annonce_bodacc",
        annonce_bodacc(
            titre="Annonce BODACC — jugement arrêtant le plan de sauvegarde accélérée",
            tribunal="Tribunal de commerce spécialisé de Nanterre", debiteur="ORPEA", siren="401 251 566",
            adresse="Puteaux (Hauts-de-Seine)", jugement="Jugement arrêtant le plan de sauvegarde accélérée",
            date_jugement=date(2023, 7, 24), date_publication=date(2023, 8, 3),
            details=[
                "Le plan est arrêté par application forcée interclasses. Les recours des créanciers et actionnaires "
                "opposants sont rejetés.",
            ],
            sources=[SRC_BODACC_PLAN, SRC_TRADINGSAT_PLAN, SRC_EASYBOURSE],
        ),
        source="Faits publics : " + SRC_BODACC_PLAN,
    ))

    out.append(Piece(
        "orpea/note-plan", d.cle, "Procédure", "Note – le plan de sauvegarde accélérée et les classes de parties affectées.pdf",
        "orpea/procedure/note-plan-et-classes.pdf", "rapport",
        f"""
<h1>Note — le plan de sauvegarde accélérée d'Orpea et les classes de parties affectées</h1>
<p class="entete">Note interne de l'étude. Elle ne reprend que des faits publiés, avec leurs sources.</p>
<h2>Chronologie</h2>
{tableau(["Date", "Événement", "Sources"], [
    ["10/06/2022", "Homologation d'un protocole de conciliation avec les banques.", f"{SRC_TRADINGSAT_CONCIL}"],
    ["25/10/2022", "Ouverture d'une seconde procédure de conciliation par le président du tribunal de commerce spécialisé de Nanterre.", f"{SRC_QDM_CONCIL} ; {SRC_MSI_CONCIL}"],
    ["Février 2023", "Accord de principe avec un groupement mené par la Caisse des Dépôts.", f"{SRC_QDM_CDC}"],
    ["24/03/2023", "Ouverture de la procédure de sauvegarde accélérée. Publication au BODACC le 04/04/2023.", f"{SRC_BODACC_SA} ; {SRC_TRADINGSAT_SA}"],
    ["Fin juin 2023", "Vote des 10 classes de parties affectées : 6 classes approuvent le plan à la majorité des deux tiers.", f"{SRC_TRADINGSAT_VOTE} ; {SRC_TRADINGSAT_VOTE_2}"],
    ["24/07/2023", "Le tribunal arrête le plan par application forcée interclasses. Publication au BODACC le 03/08/2023.", f"{SRC_BODACC_PLAN} ; {SRC_TRADINGSAT_PLAN} ; {SRC_EASYBOURSE}"],
    ["20/03/2024", "Annonce du changement de nom du groupe, qui devient Emeis.", f"{SRC_RTBF_EMEIS} ; {SRC_TRADINGSAT_EMEIS}"],
])}
<h2>Contenu du plan</h2>
<p>Le plan prévoit la conversion en capital d'environ 3,8 milliards d'euros de dette financière non sécurisée et un
apport d'argent frais de 1,55 milliard d'euros en capital. Un groupement composé de la Caisse des Dépôts, de CNP
Assurances, de la MAIF et de la MACSF vise environ 50,2 % du capital à l'issue des opérations.</p>
<p class="petit">Sources : {SRC_TRADINGSAT_PLAN} ; {SRC_QDM_CDC}</p>
""",
        source="Faits publics, sources citées dans la note",
    ))

    numeros = {"101": "E-101", "102": "E-102", "103": "E-103", "104": "E-104"}
    villes = {"101": "Rueil-Malmaison", "102": "Lyon", "103": "Bordeaux", "104": "Nice"}
    surfaces = {"101": 6400, "102": 5200, "103": 5900, "104": 7100}
    sous_loc = {
        "101": "qui exploite dans une aile de 1 200 m² un service de soins de suite et de réadaptation, moyennant une redevance annuelle de 210 000 € HT versée au preneur",
        "103": "qui exploite la cuisine centrale de 450 m² de l'établissement, moyennant une redevance annuelle de 96 000 € HT versée au preneur",
    }
    for lot, bail in BAUX.items():
        out.append(Piece(
            f"orpea/bail-{lot}", d.cle, "Immobilier", f"Bail d'établissement – lot {lot} – {villes[lot]}.pdf",
            f"orpea/immobilier/bail-lot-{lot}.pdf", "bail",
            bail_html(bail, numero=numeros[lot], ville=villes[lot], surface=surfaces[lot],
                      nature_surface="utile", destination="établissement d'hébergement pour personnes âgées dépendantes (EHPAD) et activités de soins annexes",
                      signe_le=bail.date_effet, duree_ans=12, depot_mois=6, sous_location_detail=sous_loc.get(lot)),
            baux=[bail],
        ))

    out.append(Piece(
        "orpea/pret-sequana", d.cle, "Financements", f"Contrat de prêt – {SEQUANA}.pdf",
        "orpea/financements/contrat-pret-sequana.pdf", "contrat_de_pret",
        pret_html(PRET_SEQUANA, emprunteur=PRENEUR, numero="SQ-2019-1182",
                  objet="Le prêt finance l'acquisition et la rénovation d'établissements en Île-de-France.",
                  garanties="Hypothèque de premier rang sur deux établissements du groupe.", signe_le=date(2019, 6, 21)),
        prets=[PRET_SEQUANA],
    ))
    out.append(Piece(
        "orpea/pret-atlantique", d.cle, "Financements", f"Contrat de prêt – {ATLANTIQUE}.pdf",
        "orpea/financements/contrat-pret-caisse-atlantique.pdf", "contrat_de_pret",
        pret_html(PRET_ATLANTIQUE, emprunteur=PRENEUR, numero="CAC-21-0457",
                  objet="Le prêt finance des travaux de mise aux normes de sécurité incendie dans les établissements du Sud-Ouest.",
                  garanties="Aucune sûreté réelle. Engagement de respect d'un ratio de levier financier.", signe_le=date(2021, 1, 8)),
        prets=[PRET_ATLANTIQUE],
    ))
    lignes = PRET_SEQUANA.tableau
    out.append(Piece(
        "orpea/amortissement-sequana", d.cle, "Financements", f"Tableau d'amortissement – {SEQUANA} (scan).pdf",
        "orpea/financements/tableau-amortissement-sequana.pdf", "tableau_amortissement",
        f"<h1>Tableau d'amortissement — prêt n° SQ-2019-1182</h1><p>Copie numérisée du tableau remis par {SEQUANA}.</p>",
        scans=[
            (f"Prêt n° SQ-2019-1182 — page {i + 1}", scan_image(amortissement_html(PRET_SEQUANA, numero="SQ-2019-1182", lignes=lignes[j : j + 24]), 31 + i))
            for i, j in enumerate(range(0, len(lignes), 24))
        ],
    ))

    crd, interets, total = creance_sequana()
    declaration = Creance(SEQUANA, "privilegiee", total, date(2023, 4, 21))
    out.append(Piece(
        "orpea/declaration-sequana", d.cle, "Passif", f"Déclaration de créance – {SEQUANA}.pdf",
        "orpea/passif/declaration-sequana.pdf", "declaration_de_creance",
        declaration_html(
            declaration, debiteur=DEBITEUR, procedure="sauvegarde accélérée", tribunal=TRIBUNAL,
            date_jugement=DOSSIER.date_ouverture, adresse_creancier="direction des affaires spéciales, Paris",
            detail=[("Capital restant dû sur le prêt n° SQ-2019-1182", crd),
                    ("Intérêts courus au jour du jugement d'ouverture", interets)],
            observations="La créance est garantie par une hypothèque de premier rang."),
        creances=[declaration],
    ))
    out.append(_etat_du_passif(total))
    out.append(_compte_rendu())
    return out


def _etat_du_passif(declare_sequana: D) -> Piece:
    retenu = declare_sequana - ECART_SEQUANA
    crd_atl, _ = restant_du_au(PRET_ATLANTIQUE.tableau, DOSSIER.date_ouverture, PRET_ATLANTIQUE.montant)
    lignes = [
        (SEQUANA, "privilégiée (hypothèque)", retenu),
        (ATLANTIQUE, "chirographaire", crd_atl),
        (SANTE_OUEST, "chirographaire (loyers)", D("612400.00")),
        ("Foncière Médicis Santé SA", "chirographaire (loyers)", D("241250.00")),
        ("URSSAF d'Île-de-France", "privilégiée", D("3118902.00")),
        ("Restauration Collective Atlantique SAS", "chirographaire", D("187340.55")),
    ]
    total = sum((montant for _, _, montant in lignes), D(0))
    html = f"""
<h1>État du passif — ORPEA SA</h1>
<p class="entete">Sauvegarde accélérée ouverte par jugement du {TRIBUNAL} du {jma(DOSSIER.date_ouverture)}.
État arrêté au 30/06/2023 (extrait, hors dette obligataire et hors créances intragroupe).</p>
{tableau(["Créancier", "Nature", "Montant retenu"],
         [[c, n, eur(mt)] for c, n, mt in lignes] + [["<b>Total de l'extrait</b>", "", f"<b>{eur(total)}</b>"]], {2})}
<p>Les montants retenus sont ceux vérifiés par les mandataires judiciaires au vu des pièces produites.</p>
{AVERTISSEMENT}
"""
    return Piece("orpea/etat-du-passif", DOSSIER.cle, "Passif", "État du passif – extrait au 30-06-2023.pdf",
                 "orpea/passif/etat-du-passif.pdf", "etat_du_passif", html)


def _compte_rendu() -> Piece:
    html = f"""
<h1>Compte rendu de réunion — périmètre immobilier</h1>
<p class="entete">Réunion du 12/05/2023, de 10 h à 12 h, dans les locaux de l'étude. Compte rendu fictif.</p>
<h2>Participants</h2>
<p>Pour l'étude : l'administrateur judiciaire et un collaborateur. Pour le débiteur : la directrice immobilière et
le responsable juridique. Pour {SANTE_OUEST} : son gérant.</p>
<h2>Ordre du jour</h2>
<p>1. Revue des baux des établissements. 2. Sous-locations en cours. 3. Loyers échus impayés.</p>
<h2>Échanges</h2>
<p><b>Baux.</b> Le débiteur confirme que les quatre baux d'établissements du périmètre (lots 101 à 104) sont en
cours et que les loyers postérieurs au jugement d'ouverture sont payés à leur échéance.</p>
<p><b>Sous-locations.</b> Deux établissements sont partiellement sous-loués : le lot 101 (Rueil-Malmaison) à la
Clinique de Soins de Suite Les Tilleuls SAS et le lot 103 (Bordeaux) à Restauration Collective Atlantique SAS.
Les lots 102 et 104 ne font l'objet d'aucune sous-location.</p>
<p><b>Loyers.</b> {SANTE_OUEST} indique un arriéré antérieur au jugement de 612 400,00 € sur les lots 101 et 103 et
demande un échéancier. Le débiteur propose une révision du loyer du lot 103, ramené de 1 080 000 € à 990 000 € HT
par an ; le bailleur n'a pas donné son accord à ce stade.</p>
<h2>Décisions et suites</h2>
<p>1. Le débiteur transmettra sous huit jours les attestations d'assurance des deux sous-locataires.</p>
<p>2. Une nouvelle réunion sur le loyer du lot 103 sera organisée avant le 15/06/2023.</p>
<p>3. L'étude vérifiera la déclaration de créance de {SEQUANA}, dont le montant diffère de celui retenu dans
l'état du passif provisoire.</p>
{AVERTISSEMENT}
"""
    return Piece("orpea/compte-rendu", DOSSIER.cle, "Réunions", "Compte rendu – réunion périmètre immobilier (12-05-2023).pdf",
                 "orpea/reunions/compte-rendu-2023-05-12.pdf", "compte_rendu", html)
