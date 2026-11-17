"""Dossier Camaïeu (étude A) : redressement judiciaire d'ACIAM en 2022, converti en liquidation.

Faits publics : voir corpus/SOURCES.md. Tout le reste est fictif et porte le filigrane.
"""

from datetime import date
from decimal import Decimal as D

from gabarits import (
    AVERTISSEMENT,
    amortissement_html,
    annonce_bodacc,
    avenant_html,
    bail_html,
    declaration_html,
    pret_html,
    tableau,
)
from modele import Avenant, Bail, Creance, Dossier, Piece, Pret, cents, eur, jma, restant_du_au
from rendu import scan_image

DOSSIER = Dossier(
    cle="camaieu",
    etude="a",
    nom="Camaïeu",
    debiteur="ACIAM (enseigne Camaïeu)",
    siren="881 209 647",
    procedure="liquidation_judiciaire",
    tribunal="Tribunal de commerce de Lille Métropole",
    date_ouverture=date(2022, 8, 1),
    date_publication_bodacc=date(2022, 8, 10),
    numero_repertoire="2022-LJ-0412",
    rangements=("Procédure", "Comptabilité", "Baux", "Financements", "Créances"),
)

DEBITEUR = "ACIAM SAS, exploitant l'enseigne Camaïeu, dont le siège est à Roubaix (Nord)"
TRIBUNAL = "tribunal de commerce de Lille Métropole"

SRC_BODACC_RJ = "BODACC, annonce publiée le 10/08/2022 (ACIAM, SIREN 881 209 647) — bodacc.fr"
SRC_BODACC_LJ = "BODACC, annonce publiée le 07/10/2022 (ACIAM, SIREN 881 209 647) — bodacc.fr"
SRC_EUROPE1 = "https://www.europe1.fr/societe/camaieu-place-en-liquidation-judicaire-2600-emplois-supprimes-4137304"
SRC_LALIBRE = "https://www.lalibre.be/economie/entreprises-startup/2022/09/28/camaieu-fait-faillite-2600-travailleurs-se-retrouvent-sans-emploi-ZK6ZMO44SNAZJAN3UIFPPQTRL4/"
SRC_CBNEWS = "https://www.cbnews.fr/node/71624"
SRC_MACOMMUNE_2020 = "https://www.macommune.info/camaieu-repris-par-la-financiere-immobiliere-bordelaise-avec-plus-de-2-600-salaries"
SRC_JDE_2020 = "https://www.journaldeleconomie.fr/?p=22789"
SRC_FERMETURE_1 = "https://www.macommune.info/camaieu-ferme-met-definitivement-la-cle-sous-la-porte/"
SRC_FERMETURE_2 = "https://www.objectifgard.com/actualites/gard-partout-en-france-les-rideaux-des-magasins-camaieu-se-fermeront-definitivement-ce-samedi-49867.php"
SRC_CELIO_1 = "https://fashionunited.fr/actualite/business/celio-rachete-la-marque-camaieu-aux-encheres-pour-1-8-million-d-euros/2022120830962"
SRC_CELIO_2 = "https://www.lalibre.be/economie/entreprises-startup/2022/12/07/celio-rachete-la-marque-camaieu-pour-18-million-deuros-NASVWNACQNAODPNJYVIYUK7HEY/"
SRC_CYBER = "https://fr.fashionnetwork.com/news/Camaieu-affectee-par-une-cyberattaque,1310329.html"

PRETEUR_1 = "Banque Lys & Deûle"
PRETEUR_2 = "Banque Ferrand-Vallier"
PRET_1 = Pret(PRETEUR_1, D("12000000"), D("2.40"), 60, date(2020, 10, 15), 3)
PRET_2 = Pret(PRETEUR_2, D("4500000"), D("3.10"), 48, date(2021, 2, 1), 1)

ARCADES = "SCI Les Arcades du Nord"
PICARDE = "Foncière Picarde de Commerce SAS"
PRENEUR = "ACIAM SAS"

BAUX = {
    "3": Bail("3", "centre commercial Les Arcades du Nord, 12 rue Nationale, 59000 Lille", ARCADES, PRENEUR, None, D("186000"), date(2020, 9, 1)),
    "7": Bail("7", "galerie des Arcades, 41 Grande Rue, 59100 Roubaix", ARCADES, PRENEUR, "Optique Lumière SARL", D("142500"), date(2020, 9, 1)),
    "12": Bail("12", "centre commercial Les Arcades du Nord, 8 place d'Armes, 59300 Valenciennes", ARCADES, PRENEUR, None, D("98400"), date(2020, 9, 1)),
    "15": Bail("15", "14 rue des Trois-Cailloux, 80000 Amiens", PICARDE, PRENEUR, "Fleurs & Saisons SAS", D("121200"), date(2020, 10, 1)),
    "21": Bail("21", "27 rue Ernestale, 62000 Arras", "Indivision Delcourt-Ravel", PRENEUR, None, D("76800"), date(2020, 10, 1)),
    "28": Bail("28", "5 boulevard Alexandre-III, 59140 Dunkerque", PICARDE, PRENEUR, "Cordonnerie Express du Littoral SARL", D("109800"), date(2020, 11, 1)),
}
AVENANT_12 = Avenant("12", date(2021, 4, 1), D("98400"), D("84000"))

# Comptes annuels (milliers d'euros), fictifs.
CR_2021 = {"ca": 196300, "achats": -98150, "externes": -71420, "personnel": -58960, "impots": -3210, "dotations": -6870, "autres": 4110, "financier": -1140, "exceptionnel": -2260}
CR_2022 = {"ca": 301800, "achats": -150300, "externes": -108900, "personnel": -84700, "impots": -4600, "dotations": -10400, "autres": 4700, "financier": -2100, "exceptionnel": -4400}


def _re(cr: dict[str, int]) -> int:
    return sum(cr[k] for k in ("ca", "achats", "externes", "personnel", "impots", "dotations", "autres"))


def _rn(cr: dict[str, int]) -> int:
    return _re(cr) + cr["financier"] + cr["exceptionnel"]


def k(x: int) -> str:
    """Milliers d'euros : -58900 → « -58 900 »."""
    s = f"{abs(x):,}".replace(",", " ")
    return f"-{s}" if x < 0 else s


def _crd(pret: Pret, au: date) -> D:
    return restant_du_au(pret.tableau, au, pret.montant)[0]


def _creance_banque() -> tuple[D, D, D]:
    """Capital restant dû au jugement d'ouverture, intérêts courus depuis la dernière échéance."""
    crd, derniere = restant_du_au(PRET_1.tableau, DOSSIER.date_ouverture, PRET_1.montant)
    assert derniere is not None
    jours = (DOSSIER.date_ouverture - derniere.date).days
    interets = cents(crd * PRET_1.taux / 100 * jours / 360)
    return crd, interets, crd + interets


def pieces() -> list[Piece]:
    d = DOSSIER
    out: list[Piece] = []

    out.append(Piece(
        "camaieu/bodacc-rj", d.cle, "Procédure", "BODACC – ouverture du redressement judiciaire (10-08-2022).pdf",
        "camaieu/procedure/bodacc-ouverture-rj.pdf", "annonce_bodacc",
        annonce_bodacc(
            titre="Annonce BODACC — jugement d'ouverture d'une procédure de redressement judiciaire",
            tribunal="Tribunal de commerce de Lille Métropole", debiteur="ACIAM (enseigne Camaïeu)",
            siren="881 209 647", adresse="Roubaix (Nord)",
            jugement="Jugement d'ouverture d'une procédure de redressement judiciaire",
            date_jugement=date(2022, 8, 1), date_publication=date(2022, 8, 10),
            details=[
                "Le jugement ouvre une période d'observation de six mois.",
                "Les créanciers sont invités à déclarer leurs créances entre les mains du mandataire "
                "judiciaire dans les deux mois de la publication au BODACC.",
            ],
            sources=[SRC_BODACC_RJ, SRC_EUROPE1, SRC_LALIBRE],
        ),
        source="Faits publics : " + SRC_BODACC_RJ,
    ))

    out.append(Piece(
        "camaieu/bodacc-lj", d.cle, "Procédure", "BODACC – conversion en liquidation judiciaire (07-10-2022).pdf",
        "camaieu/procedure/bodacc-conversion-lj.pdf", "annonce_bodacc",
        annonce_bodacc(
            titre="Annonce BODACC — jugement de conversion en liquidation judiciaire",
            tribunal="Tribunal de commerce de Lille Métropole", debiteur="ACIAM (enseigne Camaïeu)",
            siren="881 209 647", adresse="Roubaix (Nord)",
            jugement="Jugement prononçant la conversion du redressement judiciaire en liquidation judiciaire",
            date_jugement=date(2022, 9, 28), date_publication=date(2022, 10, 7),
            details=["Le redressement judiciaire ouvert le 1er août 2022 est converti en liquidation judiciaire."],
            sources=[SRC_BODACC_LJ, SRC_EUROPE1, SRC_LALIBRE],
        ),
        source="Faits publics : " + SRC_BODACC_LJ,
    ))

    crd1 = _crd(PRET_1, date(2022, 7, 25))
    crd2 = _crd(PRET_2, date(2022, 7, 25))
    out.append(Piece(
        "camaieu/requete", d.cle, "Procédure",
        "Demande d'ouverture d'un redressement judiciaire – ACIAM.pdf",
        "camaieu/procedure/demande-ouverture-rj.pdf", "requete",
        f"""
<p class="entete">À Mesdames et Messieurs les président et juges du {TRIBUNAL}</p>
<h1>Déclaration de cessation des paiements et demande d'ouverture d'une procédure de redressement judiciaire</h1>
<p>La société <b>ACIAM SAS</b> (SIREN 881 209 647), dont le siège est à Roubaix (Nord), exploitant l'enseigne
<b>Camaïeu</b>, représentée par son président, a l'honneur d'exposer ce qui suit.</p>
<h2>1. Présentation de la société</h2>
<p>ACIAM a été constituée en 2020 pour reprendre les actifs de Camaïeu International dans le cadre du plan de
cession arrêté par le tribunal de commerce de Lille Métropole le 17 août 2020 au profit du groupe de la
Financière immobilière bordelaise, via Hermione People &amp; Brands (HPB). Cette reprise a porté sur 511
magasins et 2 659 salariés (faits publics).</p>
<h2>2. Activité</h2>
<p>La société conçoit et distribue des vêtements et accessoires de prêt-à-porter féminin, vendus dans un réseau
de magasins situés en centre-ville et en centres commerciaux, et sur son site de vente en ligne. Les ventes en
ligne représentent environ 11 % du chiffre d'affaires. La société emploie environ 2 600 salariés.</p>
<h2>3. Endettement</h2>
<h3>3.1 Endettement à moyen terme</h3>
<p>Au 25 juillet 2022, l'endettement bancaire à moyen terme se compose de deux prêts :</p>
{tableau(["Prêteur", "Montant initial", "Durée", "Capital restant dû au 25/07/2022"], [
    [PRETEUR_1, eur(PRET_1.montant), f"{PRET_1.duree_mois} mois", eur(crd1)],
    [PRETEUR_2, eur(PRET_2.montant), f"{PRET_2.duree_mois} mois", eur(crd2)],
    ["<b>Total</b>", eur(PRET_1.montant + PRET_2.montant), "", f"<b>{eur(crd1 + crd2)}</b>"],
], {1, 3})}
<h3>3.2 Endettement à court terme</h3>
<p>Au 30 juin 2022, le passif exigible à court terme s'établit ainsi (en millions d'euros) :</p>
{tableau(["Nature", "Montant"], [
    ["Fournisseurs de marchandises et prestataires", "92,4 M€"],
    ["Dettes fiscales et sociales", "46,1 M€"],
    ["Loyers et charges impayés, dont la période des fermetures administratives", "70,2 M€"],
    ["Autres dettes", "11,6 M€"],
    ["<b>Total</b>", "<b>220,3 M€</b>"],
], {1})}
<p>Selon la direction, l'ensemble des dettes du groupe atteint environ 240 millions d'euros, dont environ
70 millions d'euros de loyers impayés de la période de la crise sanitaire.</p>
<h2>4. Origine des difficultés</h2>
<p>Les difficultés trouvent leur origine dans plusieurs causes cumulées :</p>
<p>a) les fermetures administratives des magasins en 2020 et 2021, pendant la crise sanitaire, qui ont privé la
société d'une part importante de son chiffre d'affaires ;</p>
<p>b) le différend avec plusieurs bailleurs sur les loyers de ces périodes de fermeture, qui ont été retenus
puis réclamés en justice ;</p>
<p>c) la cyberattaque subie en juin 2021, qui a paralysé les systèmes de caisse et de logistique pendant plusieurs
semaines ;</p>
<p>d) la hausse des coûts des matières premières et du transport depuis la fin de 2021 ;</p>
<p>e) la baisse durable de la fréquentation des centres-villes et des centres commerciaux.</p>
<h2>5. Derniers résultats et chiffre d'affaires</h2>
{tableau(["Exercice", "Chiffre d'affaires", "Résultat d'exploitation", "Résultat net"], [
    ["01/08/2020 – 31/03/2021 (8 mois)", "196,3 M€", "-38,2 M€", "-41,6 M€"],
    ["01/04/2021 – 31/03/2022 (12 mois)", "301,8 M€", "-52,4 M€", "-58,9 M€"],
], {1, 2, 3})}
<p>Les comptes annuels des deux exercices sont joints à la présente demande.</p>
<h2>6. Cessation des paiements</h2>
<p>La société ne peut plus faire face à son passif exigible avec son actif disponible, qui s'élève à 7,9 M€ au
25 juillet 2022. Elle sollicite l'ouverture d'une procédure de redressement judiciaire et d'une période
d'observation afin de présenter un plan de continuation.</p>
<p>Fait à Roubaix, le 25/07/2022.</p>
{AVERTISSEMENT}
""",
        prets=[],
    ))

    for exercice, cr, cr_prec, cle, nom, scan in (
        ("01/08/2020 – 31/03/2021 (8 mois)", CR_2021, None, "comptes-2021", "Comptes annuels – exercice clos le 31-03-2021.pdf", False),
        ("01/04/2021 – 31/03/2022", CR_2022, CR_2021, "comptes-2022", "Comptes annuels – exercice clos le 31-03-2022.pdf", True),
    ):
        out.append(_comptes(cle, nom, exercice, cr, cr_prec, scan))

    out.append(Piece(
        "camaieu/note-faits-publics", d.cle, "Procédure", "Note – chronologie publique de la procédure Camaïeu.pdf",
        "camaieu/procedure/note-chronologie-publique.pdf", "rapport",
        f"""
<h1>Note — chronologie publique de la procédure Camaïeu</h1>
<p class="entete">Note interne de l'étude. Elle ne reprend que des faits publiés, avec leurs sources.</p>
{tableau(["Date", "Événement", "Sources"], [
    ["17/08/2020", "Le tribunal de commerce de Lille Métropole arrête le plan de cession de Camaïeu International au profit de la Financière immobilière bordelaise (FIB), via Hermione People &amp; Brands : reprise de 511 magasins et de 2 659 salariés. L'offre concurrente de la direction (446 magasins, 2 520 emplois) est écartée.", f"{SRC_MACOMMUNE_2020} ; {SRC_JDE_2020}"],
    ["01/08/2022", "Ouverture d'une procédure de redressement judiciaire à l'égard d'ACIAM, société qui exploite l'enseigne depuis 2020. Publication au BODACC le 10/08/2022.", f"{SRC_BODACC_RJ} ; {SRC_EUROPE1}"],
    ["Septembre 2022", "Le repreneur demande à l'État une avance remboursable de 48 M€, jugée « pas réaliste » par Bercy. Il chiffre son besoin de financement à 79,2 M€ sur 8 mois.", f"{SRC_EUROPE1} ; {SRC_LALIBRE}"],
    ["Septembre 2022", "Le repreneur évalue la dette à 240 M€, dont environ 70 M€ de loyers impayés de la période Covid.", f"{SRC_CBNEWS} ; {SRC_EUROPE1}"],
    ["28/09/2022", "Conversion en liquidation judiciaire. Environ 2 600 emplois supprimés. Publication au BODACC le 07/10/2022.", f"{SRC_BODACC_LJ} ; {SRC_EUROPE1} ; {SRC_LALIBRE}"],
    ["01/10/2022", "Fermeture définitive des magasins.", f"{SRC_FERMETURE_1} ; {SRC_FERMETURE_2}"],
    ["07/12/2022", "La marque Camaïeu est vendue aux enchères à Celio pour 1,8 M€ (mise à prix 500 000 €), sans magasin ni personnel.", f"{SRC_CELIO_1} ; {SRC_CELIO_2}"],
])}
<p class="petit">La cyberattaque de juin 2021 est rapportée par : {SRC_CYBER}</p>
""",
        source="Faits publics, sources citées dans la note",
    ))

    numeros = {"3": "B-2020-03", "7": "B-2020-07", "12": "B-2020-12", "15": "B-2020-15", "21": "B-2020-21", "28": "B-2020-28"}
    villes = {"3": "Lille", "7": "Roubaix", "12": "Valenciennes", "15": "Amiens", "21": "Arras", "28": "Dunkerque"}
    surfaces = {"3": 620, "7": 540, "12": 410, "15": 480, "21": 330, "28": 450}
    sous_loc = {
        "7": "pour un corner d'optique de 45 m² situé à l'entrée du magasin, moyennant une redevance versée au preneur",
        "15": "pour un espace de vente de fleurs de 30 m² ouvrant sur la rue, moyennant une redevance versée au preneur",
        "28": "pour un stand de cordonnerie et de reproduction de clés de 20 m², moyennant une redevance versée au preneur",
    }
    for lot, bail in BAUX.items():
        bail_signe = date(bail.date_effet.year, bail.date_effet.month, 1).replace(day=1)
        piece = Piece(
            f"camaieu/bail-{lot}", d.cle, "Baux", f"Bail commercial – lot {lot} – {villes[lot]}.pdf",
            f"camaieu/baux/bail-lot-{lot}.pdf", "bail",
            bail_html(bail, numero=numeros[lot], ville=villes[lot], surface=surfaces[lot],
                      destination="vente au détail de vêtements, chaussures et accessoires de mode",
                      signe_le=bail_signe, sous_location_detail=sous_loc.get(lot)),
            baux=[bail],
        )
        out.append(piece)

    out.append(Piece(
        "camaieu/avenant-12", d.cle, "Baux", "Avenant n° 1 – bail du lot 12 – Valenciennes.pdf",
        "camaieu/baux/avenant-1-lot-12.pdf", "avenant",
        avenant_html(AVENANT_12, bail=BAUX["12"], numero_bail=numeros["12"], signe_le=date(2021, 3, 15),
                     motif="Compte tenu de la baisse de fréquentation du centre commercial, les parties sont convenues de réduire le loyer."),
        avenants=[AVENANT_12],
    ))

    out.append(Piece(
        "camaieu/pret-1", d.cle, "Financements", f"Contrat de prêt – {PRETEUR_1}.pdf",
        "camaieu/financements/contrat-pret-lys-deule.pdf", "contrat_de_pret",
        pret_html(PRET_1, emprunteur=PRENEUR, numero="LD-2020-4471",
                  objet="Le prêt finance le besoin en fonds de roulement lié à la reprise du réseau de magasins et la reconstitution des stocks.",
                  garanties="Nantissement du fonds de commerce de l'emprunteur au profit de la banque, en premier rang.",
                  signe_le=date(2020, 10, 9)),
        prets=[PRET_1],
    ))
    out.append(Piece(
        "camaieu/pret-2", d.cle, "Financements", f"Contrat de prêt – {PRETEUR_2}.pdf",
        "camaieu/financements/contrat-pret-ferrand-vallier.pdf", "contrat_de_pret",
        pret_html(PRET_2, emprunteur=PRENEUR, numero="FV-21-0093",
                  objet="Le prêt finance la rénovation de magasins et l'équipement logistique de l'entrepôt de Roubaix.",
                  garanties="Gage sur les équipements financés. Aucune autre sûreté.",
                  signe_le=date(2021, 1, 22)),
        prets=[PRET_2],
    ))
    for cle, pret, numero, fichier, nom, seed in (
        ("amortissement-1", PRET_1, "LD-2020-4471", "tableau-amortissement-lys-deule.pdf", PRETEUR_1, 11),
        ("amortissement-2", PRET_2, "FV-21-0093", "tableau-amortissement-ferrand-vallier.pdf", PRETEUR_2, 12),
    ):
        lignes = pret.tableau
        pages = [lignes[i : i + 24] for i in range(0, len(lignes), 24)]
        out.append(Piece(
            f"camaieu/{cle}", d.cle, "Financements", f"Tableau d'amortissement – {nom} (scan).pdf",
            f"camaieu/financements/{fichier}", "tableau_amortissement",
            f"<h1>Tableau d'amortissement — prêt n° {numero}</h1><p>Copie numérisée du tableau remis par {nom}.</p>",
            scans=[
                (f"Prêt n° {numero} — page {i + 1}", scan_image(amortissement_html(pret, numero=numero, lignes=bloc), seed + i))
                for i, bloc in enumerate(pages)
            ],
        ))

    out.extend(_declarations())
    return out


def _comptes(cle: str, nom: str, exercice: str, cr: dict[str, int], prec: dict[str, int] | None, bilan_scanne: bool) -> Piece:
    colonnes = ["Poste (k€)", exercice] + (["Exercice précédent (8 mois)"] if prec else [])

    def ligne(libelle: str, cle_cr: str | None, valeur=None, valeur_prec=None) -> list[str]:
        v = cr[cle_cr] if cle_cr else valeur
        out = [libelle, k(v)]
        if prec:
            out.append(k(prec[cle_cr] if cle_cr else valeur_prec))
        return out

    resultat = tableau(colonnes, [
        ligne("Chiffre d'affaires", "ca"),
        ligne("Achats consommés de marchandises", "achats"),
        ligne("Autres achats et charges externes (dont loyers)", "externes"),
        ligne("Charges de personnel", "personnel"),
        ligne("Impôts et taxes", "impots"),
        ligne("Dotations aux amortissements et provisions", "dotations"),
        ligne("Autres produits d'exploitation (dont aides publiques)", "autres"),
        ligne("<b>Résultat d'exploitation</b>", None, _re(cr), _re(prec) if prec else None),
        ligne("Résultat financier", "financier"),
        ligne("Résultat exceptionnel", "exceptionnel"),
        ligne("<b>Résultat net</b>", None, _rn(cr), _rn(prec) if prec else None),
    ], {1, 2})

    date_bilan = date(2022, 3, 31) if prec else date(2021, 3, 31)
    emprunts = round((_crd(PRET_1, date_bilan) + _crd(PRET_2, date_bilan)) / 1000)
    capitaux = 26200 + (_rn(prec) if prec else 0) + _rn(cr)
    actif = {"Immobilisations nettes": 61200, "Stocks": 48900, "Créances clients et autres": 17600, "Disponibilités": 9300} if prec else \
        {"Immobilisations nettes": 66800, "Stocks": 52300, "Créances clients et autres": 15400, "Disponibilités": 21600}
    total_actif = sum(actif.values())
    provisions = 9800 if prec else 5200
    fournisseurs, fiscales = (78400, 39700) if prec else (61300, 30200)
    autres = total_actif - capitaux - provisions - emprunts - fournisseurs - fiscales
    passif = {
        "Capitaux propres": capitaux,
        "Provisions pour risques et charges": provisions,
        "Emprunts et dettes auprès des établissements de crédit": emprunts,
        "Dettes fournisseurs": fournisseurs,
        "Dettes fiscales et sociales": fiscales,
        "Autres dettes (dont loyers échus impayés)": autres,
    }
    bilan_html = f"""
<h2>Bilan au {jma(date_bilan)} (en milliers d'euros)</h2>
{tableau(["Actif", "k€"], [[a, k(v)] for a, v in actif.items()] + [["<b>Total actif</b>", k(total_actif)]], {1})}
{tableau(["Passif", "k€"], [[p, k(v)] for p, v in passif.items()] + [["<b>Total passif</b>", k(sum(passif.values()))]], {1})}
"""
    assert sum(passif.values()) == total_actif
    html = f"""
<h1>ACIAM SAS — comptes annuels</h1>
<p class="entete">Exercice {exercice}. Comptes établis par la direction (fictifs).</p>
<h2>Compte de résultat (en milliers d'euros)</h2>
{resultat}
{'' if bilan_scanne else bilan_html}
<h2>Annexe — faits marquants</h2>
<p>{"L'exercice a été marqué par la cyberattaque de juin 2021, dont le coût est comptabilisé en résultat exceptionnel, et par le contentieux avec plusieurs bailleurs sur les loyers des périodes de fermeture." if prec else "Premier exercice de la société, d'une durée de huit mois, marqué par les fermetures administratives des magasins."}</p>
{AVERTISSEMENT}
"""
    scans = [(f"Bilan au {jma(date_bilan)} (copie numérisée)", scan_image(bilan_html, 21))] if bilan_scanne else []
    return Piece(f"camaieu/{cle}", DOSSIER.cle, "Comptabilité", nom, f"camaieu/comptabilite/{cle}.pdf", "comptes_annuels", html, scans=scans)


def _declarations() -> list[Piece]:
    commun = {
        "debiteur": DEBITEUR,
        "procedure": "redressement judiciaire",
        "tribunal": TRIBUNAL,
        "date_jugement": DOSSIER.date_ouverture,
    }
    urssaf = Creance("URSSAF Nord-Pas-de-Calais", "privilegiee", D("1284516.40"), date(2022, 9, 22))
    urssaf_bis = Creance("URSSAF Nord-Pas-de-Calais", "chirographaire", D("96233.15"), date(2022, 10, 14))
    arcades = Creance(ARCADES, "chirographaire", D("412870.00"), date(2022, 8, 30))
    textiles = Creance("Textiles Moreau-Lambert SAS", "chirographaire", D("2361045.90"), date(2022, 9, 5))
    crd, interets, total = _creance_banque()
    banque = Creance(PRETEUR_1, "nantie", total, date(2022, 9, 12))

    def piece(cle: str, nom: str, creance: Creance, html: str) -> Piece:
        return Piece(f"camaieu/{cle}", DOSSIER.cle, "Créances", nom, f"camaieu/creances/{cle}.pdf",
                     "declaration_de_creance", html, creances=[creance])

    return [
        piece("declaration-urssaf", "Déclaration de créance – URSSAF Nord-Pas-de-Calais.pdf", urssaf, declaration_html(
            urssaf, adresse_creancier="service contentieux, Lille", **commun,
            detail=[("Cotisations et contributions sociales de juin et juillet 2022", D("1201880.00")),
                    ("Majorations de retard", D("82636.40"))],
            observations="La créance de cotisations bénéficie du privilège des organismes de sécurité sociale.")),
        piece("declaration-urssaf-complementaire", "Déclaration complémentaire – URSSAF Nord-Pas-de-Calais.pdf", urssaf_bis, declaration_html(
            urssaf_bis, adresse_creancier="service contentieux, Lille", **commun,
            titre="Déclaration de créance complémentaire",
            detail=[("Pénalités et majorations complémentaires", D("71233.15")),
                    ("Frais de poursuite", D("25000.00"))],
            observations="La présente déclaration complète la déclaration du 22/09/2022.")),
        piece("declaration-arcades", f"Déclaration de créance – {ARCADES}.pdf", arcades, declaration_html(
            arcades, adresse_creancier="12 rue Nationale, 59000 Lille", **commun,
            detail=[("Loyers et charges impayés, lot 3", D("188610.00")),
                    ("Loyers et charges impayés, lot 7", D("141260.00")),
                    ("Loyers et charges impayés, lot 12", D("83000.00"))],
            observations="Les loyers sont dus au titre des baux des lots 3, 7 et 12, pour la période antérieure au jugement d'ouverture.")),
        piece("declaration-textiles", "Déclaration de créance – Textiles Moreau-Lambert.pdf", textiles, declaration_html(
            textiles, adresse_creancier="zone industrielle de la Pilaterie, 59290 Wasquehal", **commun,
            detail=[("Factures de marchandises impayées (collection automne 2022)", D("2361045.90"))],
            observations="Les factures sont jointes à la présente déclaration.")),
        piece("declaration-banque", f"Déclaration de créance – {PRETEUR_1}.pdf", banque, declaration_html(
            banque, adresse_creancier="direction des engagements, Lille", **commun,
            detail=[("Capital restant dû sur le prêt n° LD-2020-4471", crd),
                    ("Intérêts courus au jour du jugement d'ouverture", interets)],
            observations="La créance est garantie par un nantissement du fonds de commerce en premier rang. Les intérêts continuent de courir au taux contractuel.")),
    ]
