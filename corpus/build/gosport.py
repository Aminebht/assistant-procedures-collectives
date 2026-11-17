"""Dossier Go Sport (étude A) : redressement judiciaire de 2023 puis plan de cession.

Faits publics : voir corpus/SOURCES.md. Les offres partielles détaillées, les comptes, le rapport et
les déclarations de créances sont fictifs et portent le filigrane.
"""

from datetime import date
from decimal import Decimal as D

from gabarits import AVERTISSEMENT, annonce_bodacc, declaration_html, tableau
from modele import Creance, Dossier, Piece, eur

DOSSIER = Dossier(
    cle="gosport",
    etude="a",
    nom="Go Sport",
    debiteur="Groupe Go Sport",
    siren="958 808 776",
    procedure="plan_de_cession",
    tribunal="Tribunal de commerce de Grenoble",
    date_ouverture=date(2023, 1, 19),
    date_publication_bodacc=date(2023, 1, 27),
    numero_repertoire="2023-RJ-0057",
    rangements=("Procédure", "Comptabilité", "Offres de reprise", "Créances"),
)

TRIBUNAL = "tribunal de commerce de Grenoble"
DEBITEUR = "Groupe Go Sport SAS, dont le siège est à Sassenage (Isère)"

SRC_BODACC_RJ = "BODACC, annonce publiée le 27/01/2023 (Groupe Go Sport, SIREN 958 808 776) — bodacc.fr"
SRC_BODACC_RJ_FRANCE = "BODACC, annonce publiée le 03/02/2023 (Go Sport France, SIREN 428 560 031) — bodacc.fr"
SRC_BODACC_CESSION = "BODACC, annonce publiée le 05/05/2023 (plan de cession, Groupe Go Sport) — bodacc.fr"
SRC_LEJDE_RJ = "https://www.lejournaldesentreprises.com/article/le-groupe-go-sport-place-en-redressement-judiciaire-2053058"
SRC_PAPERJAM = "https://paperjam.lu/article/go-sport-place-en-redressement"
SRC_EUROPE1 = "https://www.europe1.fr/node/53559"
SRC_LEJDE_CESSION = "https://www.lejournaldesentreprises.com/article/go-sport-repris-par-la-cooperative-intersport-2060166"
SRC_FU_CESSION = "https://fashionunited.fr/actualite/business/intersport-reprend-go-sport/2023042831987"
SRC_TLF = "https://www.toute-la-franchise.com/article-intersport-rachat-go-sport-frasers"
SRC_SGB = "https://sgbonline.com/intersport-france-set-to-acquire-go-sport-out-of-receivership/"
SRC_FU_2021 = "https://fashionunited.fr/actualite/business/l-enseigne-go-sport-cedee-pour-un-euro-symbolique-a-michel-ohayon/2021120828548"
SRC_EUROPE1_2021 = "https://www.europe1.fr/economie/rallye-va-ceder-lenseigne-go-sport-pour-un-euro-4030454"

# Comptes de Go Sport France (millions d'euros), fictifs sauf l'ordre de grandeur du CA 2022.
COMPTES = {
    2021: {"ca": D("342.8"), "re": D("-9.6"), "rn": D("-18.4"), "cp": D("31.2"), "dettes": D("187.5")},
    2022: {"ca": D("301.2"), "re": D("-38.7"), "rn": D("-47.9"), "cp": D("-16.7"), "dettes": D("214.9")},
}


def m(x: D) -> str:
    return f"{str(x).replace('.', ',')} M€"


def pieces() -> list[Piece]:
    d = DOSSIER
    out: list[Piece] = []

    out.append(Piece(
        "gosport/bodacc-rj", d.cle, "Procédure", "BODACC – ouverture du redressement judiciaire (27-01-2023).pdf",
        "gosport/procedure/bodacc-ouverture-rj.pdf", "annonce_bodacc",
        annonce_bodacc(
            titre="Annonce BODACC — jugement d'ouverture d'une procédure de redressement judiciaire",
            tribunal="Tribunal de commerce de Grenoble", debiteur="Groupe Go Sport", siren="958 808 776",
            adresse="Sassenage (Isère)", jugement="Jugement d'ouverture d'une procédure de redressement judiciaire",
            date_jugement=date(2023, 1, 19), date_publication=date(2023, 1, 27),
            details=[
                "Date de cessation des paiements fixée au 5 janvier 2023. Période d'observation de six mois.",
                "Le tribunal a désigné deux administrateurs judiciaires et deux mandataires judiciaires.",
                "Les créanciers sont invités à déclarer leurs créances entre les mains des mandataires "
                "judiciaires dans les deux mois de la publication au BODACC.",
            ],
            sources=[SRC_BODACC_RJ, SRC_LEJDE_RJ, SRC_PAPERJAM],
        ),
        source="Faits publics : " + SRC_BODACC_RJ,
    ))

    out.append(Piece(
        "gosport/bodacc-rj-france", d.cle, "Procédure", "BODACC – ouverture du RJ de Go Sport France (03-02-2023).pdf",
        "gosport/procedure/bodacc-ouverture-rj-go-sport-france.pdf", "annonce_bodacc",
        annonce_bodacc(
            titre="Annonce BODACC — jugement d'ouverture d'une procédure de redressement judiciaire (filiale)",
            tribunal="Tribunal de commerce de Grenoble", debiteur="Go Sport France", siren="428 560 031",
            adresse="Sassenage (Isère)", jugement="Jugement d'ouverture d'une procédure de redressement judiciaire",
            date_jugement=date(2023, 2, 1), date_publication=date(2023, 2, 3),
            details=["Date de cessation des paiements fixée au 26 janvier 2023. Go Sport France exploite les magasins de l'enseigne."],
            sources=[SRC_BODACC_RJ_FRANCE, SRC_EUROPE1],
        ),
        source="Faits publics : " + SRC_BODACC_RJ_FRANCE,
    ))

    out.append(Piece(
        "gosport/bodacc-cession", d.cle, "Procédure", "BODACC – jugement arrêtant le plan de cession (05-05-2023).pdf",
        "gosport/procedure/bodacc-plan-de-cession.pdf", "annonce_bodacc",
        annonce_bodacc(
            titre="Annonce BODACC — jugement arrêtant un plan de cession",
            tribunal="Tribunal de commerce de Grenoble", debiteur="Groupe Go Sport et Go Sport France",
            siren="958 808 776 et 428 560 031", adresse="Sassenage (Isère)",
            jugement="Jugement arrêtant un plan de cession", date_jugement=date(2023, 4, 28),
            date_publication=date(2023, 5, 5),
            details=[
                "Le tribunal arrête le plan de cession au profit d'Intersport France, associé à Al-Mana pour les "
                "activités internationales, pour un prix de 35 M€.",
                "La reprise porte sur 72 magasins et environ 90 % des emplois : 1 446 salariés des magasins sur 1 574 "
                "et 185 salariés du siège sur 227, avec l'engagement de ne procéder à aucun licenciement économique "
                "pendant 24 mois.",
                "L'offre concurrente de Frasers Group (Sports Direct), d'un montant de 10 M€, n'est pas retenue.",
            ],
            sources=[SRC_BODACC_CESSION, SRC_LEJDE_CESSION, SRC_FU_CESSION, SRC_TLF],
        ),
        source="Faits publics : " + SRC_BODACC_CESSION,
    ))

    for annee in (2021, 2022):
        out.append(_comptes(annee))

    out.append(_rapport())
    out.extend(_offres())
    out.extend(_declarations())
    return out


def _comptes(annee: int) -> Piece:
    c = COMPTES[annee]
    prec = COMPTES.get(annee - 1)
    colonnes = ["Poste (M€)", f"Exercice {annee}"] + ([f"Exercice {annee - 1}"] if prec else [])

    def ligne(libelle: str, cle: str) -> list[str]:
        return [libelle, m(c[cle])] + ([m(prec[cle])] if prec else [])

    html = f"""
<h1>Go Sport France SAS — comptes annuels de l'exercice {annee}</h1>
<p class="entete">Exercice du 01/01/{annee} au 31/12/{annee}. Comptes établis par la direction (fictifs).</p>
<h2>Chiffres clés</h2>
{tableau(colonnes, [
    ligne("Chiffre d'affaires", "ca"),
    ligne("Résultat d'exploitation", "re"),
    ligne("Résultat net", "rn"),
    ligne("Capitaux propres à la clôture", "cp"),
    ligne("Total des dettes à la clôture", "dettes"),
], {1, 2})}
<h2>Annexe — faits marquants</h2>
<p>{"L'exercice est marqué par le changement d'actionnaire : le groupe Rallye a cédé l'enseigne au groupe Hermione People &amp; Brands pour un euro symbolique, opération approuvée par le tribunal de commerce de Paris le 7 décembre 2021 et réalisée le 10 décembre 2021." if annee == 2021 else "L'exercice est marqué par la baisse de la fréquentation, la tension sur la trésorerie et des décaissements non récurrents vers l'actionnaire, signalés par les commissaires aux comptes pour 36,3 M€. Le chiffre d'affaires s'établit à environ 300 M€."}</p>
{AVERTISSEMENT}
"""
    return Piece(f"gosport/comptes-{annee}", DOSSIER.cle, "Comptabilité",
                 f"Comptes annuels Go Sport France – exercice {annee}.pdf",
                 f"gosport/comptabilite/comptes-{annee}.pdf", "comptes_annuels", html)


def _rapport() -> Piece:
    html = f"""
<h1>Rapport du mandataire judiciaire sur les offres de reprise</h1>
<p class="entete">Redressement judiciaire de Groupe Go Sport et de Go Sport France — {TRIBUNAL}. Rapport du 24/04/2023 (fictif,
sauf les faits publics signalés).</p>
<h2>1. Présentation du groupe</h2>
<p>Le groupe Go Sport distribue des articles et équipements de sport par un réseau de magasins intégrés en France,
exploités par Go Sport France, et par des magasins affiliés à l'international. Au jour de l'ouverture, il employait
environ 2 160 salariés et réalisait un chiffre d'affaires d'environ 300 M€ en 2022 (faits publics).</p>
<h2>2. Origine des difficultés</h2>
<p>Les difficultés tiennent à la baisse de la fréquentation des magasins, à un sous-investissement durable dans le
réseau et à des décaissements non récurrents de 36,3 M€ au profit de l'actionnaire, signalés par les commissaires
aux comptes (faits publics). Les comptes de Go Sport France font apparaître un résultat net de -18,4 M€ en 2021 et
de -47,9 M€ en 2022.</p>
<h2>3. Les offres reçues</h2>
<p>Une vingtaine d'offres ont été déposées (fait public). Elles se répartissent en deux offres globales et des
offres partielles portant sur quelques magasins.</p>
{tableau(["Candidat", "Périmètre", "Prix", "Emplois repris"], [
    ["Intersport France, avec Al-Mana pour l'international", "72 magasins, siège et marque", "35 M€", "1 446 salariés des magasins et 185 du siège, sans licenciement économique pendant 24 mois"],
    ["Frasers Group (Sports Direct)", "offre globale", "10 M€", "non détaillé dans le présent rapport"],
    ["Sportéa Reprise SAS (offre améliorée du 17/04/2023)", "3 magasins", "1 650 000 €", "64 salariés"],
    ["Outdoor Dauphiné Partenaires SAS", "1 magasin et stock", "780 000 €", "18 salariés"],
])}
<p>Les montants des offres globales sont publics. Les offres partielles sont présentées dans les pièces jointes.</p>
<h2>4. Avis</h2>
<p>Le mandataire judiciaire émet un avis favorable à l'offre d'Intersport France, qui préserve le plus grand nombre
d'emplois et présente le prix le plus élevé. Les offres partielles portent sur des magasins compris dans le
périmètre de l'offre globale et deviendraient sans objet si celle-ci était retenue.</p>
<h3>Sources des faits publics</h3>
<p class="petit">{SRC_LEJDE_RJ}</p><p class="petit">{SRC_PAPERJAM}</p><p class="petit">{SRC_LEJDE_CESSION}</p>
<p class="petit">{SRC_FU_CESSION}</p><p class="petit">{SRC_TLF}</p><p class="petit">{SRC_SGB}</p>
{AVERTISSEMENT}
"""
    return Piece("gosport/rapport-offres", DOSSIER.cle, "Offres de reprise",
                 "Rapport du mandataire judiciaire sur les offres.pdf",
                 "gosport/offres/rapport-mandataire-offres.pdf", "rapport", html)


def _offre(cle: str, nom: str, titre: str, date_offre: str, corps: str) -> Piece:
    html = f"""
<h1>{titre}</h1>
<p class="entete">Offre de reprise partielle déposée au greffe du {TRIBUNAL} le {date_offre}, dans le cadre du
redressement judiciaire de Go Sport France.</p>
{corps}
{AVERTISSEMENT}
"""
    return Piece(f"gosport/{cle}", DOSSIER.cle, "Offres de reprise", nom, f"gosport/offres/{cle}.pdf", "offre_de_reprise", html)


def _offres() -> list[Piece]:
    initiale = _offre(
        "offre-sportea-initiale", "Offre de reprise – Sportéa Reprise (initiale, 03-04-2023).pdf",
        "Offre de reprise de Sportéa Reprise SAS", "03/04/2023",
        f"""
<h2>1. Le candidat</h2>
<p>Sportéa Reprise SAS, société holding d'un réseau de magasins de sport indépendants en Rhône-Alpes.</p>
<h2>2. Périmètre</h2>
<p>L'offre porte sur 2 magasins : Grenoble – Grand Sablon et Chambéry – Bissy, avec leurs stocks et leurs baux.</p>
<h2>3. Prix</h2>
{tableau(["Élément", "Prix"], [
    ["Éléments incorporels (droits aux baux, clientèle)", eur(700000)],
    ["Éléments corporels (mobilier, agencements)", eur(200000)],
    ["Stocks, à la valeur d'inventaire plafonnée", eur(300000)],
    ["<b>Total</b>", f"<b>{eur(1200000)}</b>"],
], {1})}
<h2>4. Emplois</h2>
<p>Reprise de 41 salariés sur les 52 affectés aux deux magasins.</p>
<h2>5. Conditions suspensives</h2>
<p>Accord des bailleurs sur la cession des baux ; obtention d'un financement bancaire de 900 000 €.</p>
<h2>6. Validité</h2>
<p>L'offre est valable jusqu'à l'audience d'examen des offres.</p>
""")
    amelioree = _offre(
        "offre-sportea-amelioree", "Offre de reprise – Sportéa Reprise (améliorée, 17-04-2023).pdf",
        "Offre améliorée de Sportéa Reprise SAS", "17/04/2023",
        f"""
<p>La présente offre annule et remplace l'offre déposée le 03/04/2023.</p>
<h2>1. Périmètre</h2>
<p>L'offre porte désormais sur 3 magasins : Grenoble – Grand Sablon, Chambéry – Bissy et Annecy – Seynod, avec leurs
stocks et leurs baux.</p>
<h2>2. Prix</h2>
{tableau(["Élément", "Prix"], [
    ["Éléments incorporels (droits aux baux, clientèle)", eur(950000)],
    ["Éléments corporels (mobilier, agencements)", eur(250000)],
    ["Stocks, à la valeur d'inventaire plafonnée", eur(450000)],
    ["<b>Total</b>", f"<b>{eur(1650000)}</b>"],
], {1})}
<h2>3. Emplois</h2>
<p>Reprise de 64 salariés sur les 71 affectés aux trois magasins, avec maintien de l'ancienneté.</p>
<h2>4. Conditions suspensives</h2>
<p>Accord des bailleurs sur la cession des baux. La condition de financement bancaire est levée : le candidat
justifie d'un accord de financement.</p>
<h2>5. Engagement</h2>
<p>Le candidat s'engage à maintenir l'activité des trois magasins pendant au moins deux ans.</p>
""")
    outdoor = _offre(
        "offre-outdoor-dauphine", "Offre de reprise – Outdoor Dauphiné Partenaires (10-04-2023).pdf",
        "Offre de reprise d'Outdoor Dauphiné Partenaires SAS", "10/04/2023",
        f"""
<h2>1. Le candidat</h2>
<p>Outdoor Dauphiné Partenaires SAS, spécialiste de la location et de la vente de matériel de montagne.</p>
<h2>2. Périmètre</h2>
<p>L'offre porte sur 1 magasin, Voiron, et sur le stock de matériel de ski de l'entrepôt régional.</p>
<h2>3. Prix</h2>
{tableau(["Élément", "Prix"], [
    ["Droit au bail et agencements du magasin de Voiron", eur(330000)],
    ["Stock de matériel de ski", eur(450000)],
    ["<b>Total</b>", f"<b>{eur(780000)}</b>"],
], {1})}
<h2>4. Emplois</h2>
<p>Reprise de 18 salariés sur 23.</p>
<h2>5. Conditions suspensives</h2>
<p>Aucune.</p>
""")
    return [initiale, amelioree, outdoor]


def _declarations() -> list[Piece]:
    commun = {
        "debiteur": DEBITEUR,
        "procedure": "redressement judiciaire",
        "tribunal": TRIBUNAL,
        "date_jugement": DOSSIER.date_ouverture,
    }
    urssaf = Creance("URSSAF Rhône-Alpes", "privilegiee", D("742118.60"), date(2023, 3, 2))
    fournisseur = Creance("Montagne Équipement Import SAS", "chirographaire", D("1908334.00"), date(2023, 3, 15))
    bailleur = Creance("SCI Parc des Alpes Commerce", "chirographaire", D("286450.00"), date(2023, 3, 20))

    def piece(cle: str, nom: str, creance: Creance, html: str) -> Piece:
        return Piece(f"gosport/{cle}", DOSSIER.cle, "Créances", nom, f"gosport/creances/{cle}.pdf",
                     "declaration_de_creance", html, creances=[creance])

    return [
        piece("declaration-urssaf", "Déclaration de créance – URSSAF Rhône-Alpes.pdf", urssaf, declaration_html(
            urssaf, adresse_creancier="service contentieux, Lyon", **commun,
            detail=[("Cotisations et contributions sociales de décembre 2022 et janvier 2023", D("701540.00")),
                    ("Majorations de retard", D("40578.60"))],
            observations="La créance de cotisations bénéficie du privilège des organismes de sécurité sociale.")),
        piece("declaration-montagne-equipement", "Déclaration de créance – Montagne Équipement Import.pdf", fournisseur, declaration_html(
            fournisseur, adresse_creancier="ZA des Glières, 74000 Annecy", **commun,
            detail=[("Factures de marchandises impayées (saison d'hiver 2022-2023)", D("1908334.00"))],
            observations="Les factures sont jointes. Le créancier revendique en outre les marchandises livrées sous réserve de propriété.")),
        piece("declaration-parc-des-alpes", "Déclaration de créance – SCI Parc des Alpes Commerce.pdf", bailleur, declaration_html(
            bailleur, adresse_creancier="avenue de l'Europe, 38100 Grenoble", **commun,
            detail=[("Loyers et charges impayés du magasin de Grenoble – Grand Sablon", D("286450.00"))],
            observations="Le bail du magasin de Grenoble – Grand Sablon est en cours.")),
    ]
