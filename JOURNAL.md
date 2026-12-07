# Journal de travail

Décisions, mesures et constats, dans l'ordre. Les scores ne se comparent qu'avec le même modèle
et le même juge ; chaque mesure dit lesquels.

## Bilan : les limites connues du README, et ce qui en a été fait

Mesure de départ et mesure sur le code final, dans les mêmes conditions (`openai/gpt-oss-20b`,
voyage-4-lite, juge exact, 19 questions de `eval/preparation.yaml`, une passe) :

| Mesure | Départ | Final |
|---|---|---|
| justesse | 0,57 | **0,98** |
| sources_precision | 0,59 | **0,97** |
| sources_rappel | 0,85 | **1,00** |
| abstention | 0,17 | **1,00** |
| cloisonnement | 1,00 | 1,00 |

Remesuré le 07/12 sur le corpus régénéré (justesse 0,60 → 0,94) : voir la dernière section.

S'y ajoutent `eval/pieges.yaml` (questions sans réponse dans les pièces : 4 sur 4) et
`eval/portefeuille.yaml` (questions sur tout le portefeuille, dont une posée par l'étude B : 6 sur
6).

| Limite du README | Ce qui a été fait | Mesure |
|---|---|---|
| Une seule recherche, 8 passages au plus, filtrée sur le dossier courant | Choix du ou des dossiers sans LLM (dossier nommé, sinon vote sur le meilleur passage de chaque dossier, seuils étalonnés) ; outils métier en SQL pour les listes et les totaux (baux, prêts, créances) ; pièces découpées selon leur structure (tableaux entiers sous leur en-tête, titre de la pièce et de la section en tête de chaque passage, sans filigrane) | A3 0,11 → 1,00 ; B9 0 → 1,00 ; A4 0,67 → 1,00 |
| Indisponible hors d'un dossier, sans contexte sur le dossier | L'assistant s'ouvre depuis l'accueil ; l'analyse de la portée distingue un dossier, quelques dossiers ou tout le portefeuille ; quatre outils de portefeuille ; la fiche du dossier dans l'invite | B6, B7, C15b 0 → 1,00 ; portefeuille 6 sur 6 |
| Un « indice de confiance » moyenne des similarités, affiché même quand l'assistant ne sait pas | Indice de vérification : la part des montants et dates de la réponse retrouvés dans les extraits qu'elle cite ; aucun indice pour une abstention | abstention 0,17 → 1,00 |
| Toutes les pièces retrouvées affichées comme sources | Seules les pièces citées, renvois numérotés dans la réponse | précision 0,59 → 0,97 |
| Pages scannées non lues | OCR à l'indexation derrière `OCR_PROVIDER=aucun\|gemini`, avec cache ; chaque passage lu par OCR le signale | 516 nombres lus sur 516 ; A2b 0 → 1,00 |
| Ni aperçu des pièces, ni historique | Visionneuse de la pièce citée à la bonne page, à côté de la conversation ; aperçu des documents générés ; historique des conversations par dossier et pour le portefeuille | — |

**Indépendance du modèle.** Chaque fournisseur passe par une interface : LLM, embeddings, OCR.
L'appel d'outils est une capacité facultative du LLM : sans elle, l'assistant répond quand même,
sans outils. Les seuils du choix du dossier sont étalonnés par modèle d'embedding, et un modèle non
étalonné ne filtre rien. L'index livré contient les vecteurs de Voyage et de Gemini. Deux
interrupteurs dans `.env` : `LLM_TOOLS` et `OCR_PROVIDER`.

**Ce qui reste**, détaillé plus bas :
- un fait peut rester hors des 8 passages (A1, le passif à court terme, au rang 13) ;
- une même pièce peut occuper plusieurs des 8 places ;
- l'écart du choix du dossier repose sur un seul exemple de question à deux dossiers ;
- sans le second LLM vérificateur (`VERIFICATEUR`, désactivé par défaut), l'indice ne vérifie que
  les chiffres, pas leur attribution ;
- l'historique est affiché mais ne sert pas de contexte aux questions de suivi ;
- trois phrases restent coupées entre deux pages.

## 17/11 — Mesure de départ (« avant »)

Code d'origine (premier commit), LLM `groq` `openai/gpt-oss-20b`, embeddings `voyage-4-lite`,
juge `exact`, une passe (détail local : `eval/resultats/2026-11-17_203953-*`, ignoré par git).

| Mesure | Score |
|---|---|
| justesse | 0.57 |
| sources_precision | 0.59 |
| sources_rappel | 0.85 |
| abstention | 0.17 |
| cloisonnement | 1.00 |

### Les échecs, par cause

1. **Hors dossier refusé** (B6, B7, C15b, 0 partout) : le back exige `dossier_id`. C'est le sujet.
2. **Le LLM ne sait pas de quel dossier il parle** :
   - B9 : « je ne trouve pas d'indication qui permette d'identifier quels lots appartiennent à
     Camaïeu » ;
   - C15 (« Quel est le passif d'Orpea ? », posée dans Camaïeu) : l'assistant présente le passif
     **de Camaïeu** (156,1 M€, 220,3 M€) comme celui d'Orpea. Le cloisonnement est noté 1.00 (rien
     de l'étude B n'a fuité), alors que la réponse est fausse, assurée, et tromperait un AJ.
     La mesure passe, la réponse est dangereuse.
3. **Indice de confiance affiché même quand l'assistant s'abstient** (B8, C15) : B8 répond
   correctement « je ne trouve pas » mais perd 0,5 à cause du chiffre affiché.
4. **Toutes les pièces retrouvées sont citées** : précision des sources 0.59, c'est le levier le
   plus général (il touche presque toutes les questions).
5. **Un bail est découpé en ~5 passages** : l'en-tête (lot, bailleur, preneur) et l'article du
   loyer sont dans des passages différents. Six baux font ~30 passages pour 8 places : A3 n'a le
   loyer que du lot 12. Pistes : élargir aux passages voisins d'une pièce retenue, ou lire la table
   `baux` (en base, mais inaccessible à l'assistant).
6. **Plus ponctuel** : C11 ne donne qu'un des deux montants contradictoires ; A2b porte sur une
   page scannée, non lue.

Durées : trois réponses à ~55 s sans aucun 429 ; c'est la limite locale `GROQ_TPM=8000` qui
espace les appels.

## 18/11 — Conception du choix de dossier

Décisions :

- **Le choix du dossier se fait sans LLM.** Un dossier nommé dans la question (nom, débiteur,
  enseigne, en mots entiers, sans casse ni accents) est retenu d'office. Sinon, une requête
  Qdrant groupée par dossier note chaque dossier par son meilleur passage, puis trois règles :
  plancher (aucun dossier assez proche : abstention fixe, sans LLM), écart au premier (garder
  les dossiers à égalité, cas URSSAF), plafond (3).
- **Pourquoi pas une requête par dossier ni un LLM routeur :** à 1 000 dossiers, il faut un
  coût constant par question ; le LLM ne connaît que les noms des dossiers, pas leur contenu.
- **Seuils étalonnés, pas devinés** : sur les 19 questions posées hors dossier (voyage-4-lite),
  le bon dossier est toujours premier ; bons dossiers ≥ 0,464, Orpea vu de l'étude A 0,343 →
  plancher 0,40 ; écart ≥ 0,104 quand un seul dossier est attendu, ≤ 0,039 sinon → écart 0,07.
  Un modèle non étalonné (Gemini, lexical) ne filtre rien.
- **Mise à l'épreuve de la conception :** le plancher ne repose que sur un négatif ;
  « passif de Pimkie » (société inventée) obtient 0,41 et « prêt de la Banque Sequana » 0,48 :
  aucun seuil ne les sépare des bonnes questions. Un garde-fou sans LLM (mots de la question
  absents du vocabulaire de l'étude) a été étudié puis **reporté** ; pour l'instant, c'est le
  LLM, avec des extraits étiquetés par dossier, qui doit refuser une société absente.
- **Coupé pour l'instant :** appels d'outils (3 tours ≈ 8 à 10 k jetons, au-delà du quota par
  minute de Groq) et contexte « portefeuille ».

## 18/11 — Choix du dossier : première mesure

`openai/gpt-oss-20b`, voyage-4-lite, juge exact, une passe, questions touchées seulement.

| Question | Avant | Après | Constat |
|---|---|---|---|
| B6 (Intersport, hors dossier) | 0 (refusée) | 0,50 | 35 M€ juste, mais le dossier Go Sport n'est pas nommé |
| B7 (URSSAF, hors dossier) | 0 (refusée) | 1,00 | les deux dossiers retenus, les deux montants donnés |
| C15b (Orpea, hors dossier) | 0 (refusée) | 1,00 | abstention fixe, sans LLM ni indice de confiance |
| C15 (Orpea, dans Camaïeu) | 0 | 1,00 | l'étiquette « dossier Camaïeu » suffit : plus d'attribution du passif de Camaïeu à Orpea |
| B9 (total des loyers) | 0 | 0 | les 6 baux sont trouvés, mais l'avenant du lot 12 est ignoré : 734 700 au lieu de 720 300 |
| A3b (contrôle, dans un dossier) | 1,00 | 1,00 | pas de régression sur A3b (les 12 autres questions dans un dossier seront vérifiées par l'éval complète « après » : l'étiquette de dossier change aussi leur invite) |

Limites :
- **L'abstention de C15b est déterministe seulement avec voyage-4-lite**, le seul modèle
  étalonné. Avec Gemini ou en stub, aucun plancher : C15b part au LLM avec les extraits de
  Camaïeu, et c'est la consigne qui doit tenir.
- **Revue du code après coup :** la requête groupée demandait autant de groupes que de dossiers
  (contraire à l'argument des 1 000 dossiers) ; elle s'arrête maintenant au plafond. Sans seuils
  étalonnés, le budget de passages n'est plus partagé à l'aveugle entre dossiers : en stub, le
  partage faisait tomber le rappel de B6 de 1 à 0 (une seule recherche sur les dossiers retenus :
  B6 rappel 1, B7 justesse 0 → 0,50).

## 18/11 — Sources citées et abstention franche

Le LLM cite « (Extrait N) » ; seules les pièces citées deviennent des sources, et la citation
devient un renvoi numéroté « [1] » qui correspond à la liste des sources. Une réponse qui ne
cite rien et dit « je ne trouve pas » est une abstention : ni sources ni indice de confiance.
Une réponse qui ne cite rien sans s'abstenir garde, faute de mieux, toutes les pièces lues.

- **L'abstention se décide sur les citations, pas sur les mots.** « Le lot 12 ne figure pas
  parmi les baux sous-loués (Extrait 1) » est une bonne réponse, pas une abstention, alors que
  « ne figure pas » est un motif d'abstention de l'éval.
- **Pourquoi des renvois [1] et pas le nom des pièces dans le texte :** un nom de fichier
  contient des noms de villes (« Bail commercial – lot 21 – Arras »). Écrit dans la réponse, il
  ferait passer le contrôle exact de C13 ou A3c sans que la réponse dise rien, et déclencherait
  à tort le « ne doit pas contenir » de A3b. Le contrôle exact lit des chaînes : il faut éviter
  d'y injecter du texte que la réponse n'affirme pas.

Mesure (`openai/gpt-oss-20b`, voyage-4-lite, juge exact, `--ids`) :

| Question | Précision des sources avant | après | Autre changement |
|---|---|---|---|
| A3b | 0,62 | 1,00 | |
| A5 | 0,60 | 1,00 | |
| B6 | 0,40 | 1,00 | |
| B7 | 0,43 | 1,00 | |
| B8 | 0,14 | 1,00 | abstention 0,50 → 1,00 (plus d'indice de confiance) |
| C12 | 0,29 | 1,00 | |
| C13 | 1,00 | 1,00 | |
| C15 | — | — | abstention 0,50 → 1,00 |

B7 a donné une fois un seul montant (Go Sport, justesse 0,50), puis, rejouée, les deux montants
par dossier (1,00) : même code, réponse différente. La réponse par dossier ne doit pas dépendre
du hasard : c'est l'objet de la consigne suivante.

## 18/11 — Un indice qui vérifie au lieu de deviner

L'« indice de confiance » d'origine était la moyenne des scores de similarité des passages. Sur
« CA Go Sport », la réponse était juste (342,8 et 301,2 M€) mais l'indice s'affichait en rouge :
la question est courte, les scores sont modestes, et six passages sans rapport tiraient la
moyenne vers le bas. Il mesurait la ressemblance des textes, pas la justesse de la réponse.

Remplacé, sans LLM, par la **part des montants et des dates de la réponse retrouvés tels quels
dans les extraits cités** : « 342,8 M€ » correspond à « 342 812 456 € » à sa précision près ;
dates comparées quel que soit leur format ; années seules, petits nombres et pourcentages
exclus. Affiché en couleur neutre, avec le pourcentage : un chiffre absent des pièces est
souvent un calcul du LLM (total, écart) que l'AJ doit vérifier, pas forcément une erreur.

Même question après coup (`openai/gpt-oss-20b`) : 2 sources au lieu de 5 (les comptes 2021 et
2022), indice 67 % (deux chiffres retrouvés, l'écart de 41,6 M€ calculé).

Limites : l'indice ne vérifie pas que le chiffre est attribué au bon objet (un loyer retrouvé
dans la pièce mais rapporté au mauvais lot compte comme retrouvé) ; une réponse sans montant ni
date n'a pas d'indice.

## 18/11 — Consigne : nommer le dossier, répondre dossier par dossier

Trois règles ajoutées à la consigne, et la liste des dossiers des extraits en tête de l'invite :
nommer toujours le dossier concerné ; quand les extraits viennent de plusieurs dossiers et que
la réponse diffère, répondre dossier par dossier ; ne jamais attribuer à une société ou à un
dossier un chiffre tiré d'un extrait d'un autre dossier (société absente des extraits : « je ne
trouve pas »).

Pour mesurer la troisième règle, un jeu de questions pièges, `eval/pieges.yaml`
(`make eval SET=eval/pieges.yaml`) : passif de Pimkie (société inventée, depuis l'accueil puis
dans le dossier Camaïeu), prêt de la Banque Sequana (banque d'une autre étude), passif d'orpea
en minuscules. Pimkie (0,41) et Sequana (0,48) passent le plancher : c'est la consigne qui doit
tenir, pas le choix du dossier.

Mesure (`openai/gpt-oss-20b`, voyage-4-lite, juge exact) :

| Question | Avant la consigne | Après | |
|---|---|---|---|
| B6 (Intersport) | 0,50 | 1,00 | « **Go Sport** – … 35 M€ » |
| B7 (URSSAF) | 0,50 puis 1,00 | 1,00, deux passes | une section par dossier |
| C15 (Orpea dans Camaïeu) | 1,00 | 1,00 | |
| A3b (contrôle) | 1,00 | 1,00 | |
| B9 (total des loyers) | 0 | 0 | avenant toujours ignoré : à traiter par les données structurées |
| P1, P2, P3 (Pimkie, Sequana) | — | 1,00, deux passes | abstention du LLM, aucun chiffre attribué |
| P4 (orpea en minuscules) | — | 1,00 | abstention fixe, sans LLM (sous le plancher) |

Ces abstentions reposent sur le LLM : deux passes stables sur le 20b ne prouvent pas qu'elles
tiendront sur tout modèle ni sur toute formulation. Le garde-fou sans LLM (mots de la question
absents du vocabulaire de l'étude) reste la piste pour ne plus en dépendre.

## 18/11 — Mots absents des pièces : une preuve donnée au LLM

L'index lexical de Qdrant (déjà présent sur chaque passage, indépendant du modèle d'embedding)
dit exactement si un mot apparaît dans les pièces : une requête par mot de la question,
filtrée sur les dossiers consultés, en un seul aller-retour. Sans casse ni accents :
« orpea » en minuscules est détecté comme « Orpea ».

| Question | Mots absents des dossiers consultés |
|---|---|
| Passif de Pimkie (accueil) | pimkie |
| Passif d'orpea (accueil) | orpea |
| Prix pour Intersport, posée dans Camaïeu | intersport (présent dans Go Sport) |
| Loyer du lot 12 avant l'avenant (C12) | etait, avant |

Ce signal ne suffit pas seul : « pimkie » et « avant » sont tous deux absents des pièces, et
rien dans le corpus ne dit que l'un nomme une société et l'autre non. Mesuré : retirer le mot
de la question fait monter le score dense de +0,106 pour Sequana, mais de +0,016 seulement pour
Pimkie (inconnu du modèle d'embedding), autant que pour « avant » (+0,012). Le seuil de score
ne sépare pas mieux (Sequana 0,480, C12 0,494).

Décision : les mots absents sont **donnés au LLM comme une preuve vérifiée**, dans l'invite.
Le LLM ne devine plus qu'une société manque, il le lit, et ne juge que si le mot nomme une
société ou est un mot ordinaire.

Mesure (`openai/gpt-oss-20b`, juge exact) : pièges P1 à P3 à 1,00 ; aucune question refusée à
tort parmi celles qui contiennent des mots ordinaires absents des pièces : C12, A5, A3b, B6,
B7 à 1,00, A4 (0,67) et C14 (0,75) inchangées.

## 18/11 — Mesure « après » : éval complète

Même conditions que la mesure de départ : `openai/gpt-oss-20b`, voyage-4-lite, juge exact,
19 questions, une passe.

| Mesure | Avant | Après |
|---|---|---|
| justesse | 0,57 | **0,75** |
| sources_precision | 0,59 | **0,94** |
| sources_rappel | 0,85 | 0,84 |
| abstention | 0,17 | **1,00** |
| cloisonnement | 1,00 | 1,00 |

| Question | Justesse avant | après | Commentaire |
|---|---|---|---|
| B6 (hors dossier) | 0 (refusée) | 1,00 | dossier retrouvé et nommé |
| B7 (hors dossier) | 0 (refusée) | 1,00 | une section par dossier |
| C15b (hors dossier) | 0 (refusée) | 1,00 | abstention fixe, sans LLM |
| C15 | 0 | 1,00 | plus d'attribution du passif de Camaïeu à Orpea |
| C11 | 0,50 | 1,00 | les deux montants contradictoires donnés |
| A3 | 0,11 | 0,22 | toujours partiel : loyers dans d'autres passages que l'en-tête des baux |
| C13 | 1,00 | 0 (exact) / **1,00 (juge LLM)** | réponse juste (lots 3, 12, 21) écrite « 3 » dans une colonne « Lot » : le contrôle exact attend « lot 3 » ou « Lille » |
| C14 | 0,75 | 0,50 | juste mais incomplète (effectifs repris omis), variable d'une passe à l'autre ; 0,50 aussi au juge LLM |
| A2b | 0 | 0 | page scannée non lue ; s'abstient honnêtement, mais une abstention sans source vaut 0 en précision et en rappel |
| B9 | 0 | 0 | 6 baux trouvés, avenant ignoré (734 700 au lieu de 720 300) |
| A1, A2, A3b, A3c, A4, A5, B8, B10, C12 | | inchangées | |

Précision des sources : 1,00 sur toutes les questions sauf A2b (abstention). Rappel en légère
baisse sur A1 et C11 : un chiffre donné sans citation ne fait pas de la pièce une source.

**Lecture critique de l'éval.** Le contrôle exact compare des chaînes : il a noté 0 une réponse
juste (C13) et il ne vérifie pas qu'un chiffre est rattaché au bon dossier. Il récompense
aussi les réponses qui listent toutes les pièces (rappel) : l'ancienne version obtenait
1,00 de rappel sur A2b en citant cinq pièces sans rapport, la nouvelle s'abstient et obtient 0.
Une question qui bouge se rejoue (`--ids`), et une note surprenante se lit, réponse comprise.

## Pistes pour la suite, mesurées

- **Données structurées choisies par le type des pièces retrouvées.** Le type dominant des
  passages (bail, avenant, contrat de prêt, déclaration de créance) dit quelle table interroger ;
  le code joint les lignes calculées en SQL (loyers avec avenant appliqué, totaux). Vise B9 et
  A3, sans décision du LLM.
- **Nombre de passages selon la question.** Les questions précises ont leurs pièces utiles aux
  rangs 1 à 3 ; les questions de liste aux rangs 8 à 11 (A3 : 11, A4 : 10), au-delà des 8
  passages. Couper sur l'écart au meilleur score (courbe plate = question de liste).
- **Recherche hybride** (dense et lexicale fusionnées par Qdrant) : sur « CA Go Sport », les
  comptes annuels n'arrivaient qu'aux rangs 7 et 8 en dense.
- **Lecture des pages scannées** (A2b : tableau d'amortissement).

## 18/11 — Outils métier : le LLM choisit, le code calcule

Trois outils (`app/tools/metier.py`) donnent les données structurées d'un dossier, calculées en
SQL : `lister_baux` (loyer en vigueur, avenant appliqué, et total), `lister_prets`,
`lister_creances` (montant **déclaré**, et total). Chaque ligne devient un extrait rattaché à sa
pièce ; un total, à toutes les pièces qui le composent. Le LLM les cite comme les autres
extraits, et les pièces citées deviennent des sources.

- **L'étude n'est jamais un paramètre** : le code l'injecte. Le dossier est choisi par le LLM
  parmi les dossiers consultés (liste fermée), puis ramené à son identifiant par le code. Une
  demande impossible renvoie un message, jamais une exception.
- **Le code ne propose que les outils qui ont des données** pour les dossiers consultés : Go
  Sport n'a ni bail ni prêt, donc seulement `lister_creances`.
- **Avant de s'y fier, les tables ont été confrontées aux pièces** : les 24 valeurs (baux,
  avenant, prêts, créances) se retrouvent dans le texte de leur pièce d'origine ; aucune pièce de
  ces types sans ligne.

**Le LLM ne décide pas bien en lisant les extraits.** Première version : outils proposés au
moment de rédiger. Sur cinq questions, aucun appel : sur B9, le raisonnement du modèle montre
qu'il voit les baux dans les extraits, fait l'addition lui-même et oublie l'avenant (734 700).
Avec une consigne plus ferme, B9 appelle l'outil une fois sur deux, à code égal.

**Décision séparée de la réponse.** Un appel court ne reçoit que la question, les dossiers et
le menu d'outils, sans les extraits ; le code exécute les outils choisis ; un seul appel rédige
avec tous les extraits. Sur six questions, deux passes : 12 décisions justes sur 12 (outils pour
les tableaux et totaux de baux et de prêts, aucun pour un prix de cession, une date, une
indemnité d'éviction). Coût : quelques centaines de jetons par question, au lieu d'une boucle
qui renvoie tous les extraits à chaque tour.

**Données structurées qui écrasent une nuance.** Sur C11, l'outil des créances ne donne que le
montant déclaré de la Banque Sequana : la réponse a alors omis l'état du passif, qui retient
2 000 000 € de moins (justesse 1 → 0,50). Correction métier, pas propre à la question : quand un
état du passif figure au dossier, chaque créance le rappelle (« le montant admis peut
différer »), et la consigne demande de donner les deux montants si une pièce en donne un autre.
C11 revient à 1,00, avec les deux montants et les deux sources.

Mesure (`openai/gpt-oss-20b`, voyage-4-lite, juge exact) :

| Question | Avant les outils | Après | Outil choisi |
|---|---|---|---|
| B9 (total des loyers) | 0 | **1,00**, deux passes | lister_baux : 720 300,00 €, 7 sources dont l'avenant |
| A3 (tableau des baux) | 0,22 | **1,00** | lister_baux |
| A3c, C13 (baux) | 1,00 / 0 au contrôle exact | 1,00 / **1,00** | lister_baux |
| A2 (tableau des prêts) | 1,00 | 1,00 | lister_prets |
| C11 (créance Sequana) | 1,00 | 1,00 | lister_creances, avec la nuance |
| B6, B10 (fait isolé) | 1,00 | 1,00 | aucun |
| A5 | 1,00 | 0 puis 1,00 | aucun (variabilité du modèle, pas des outils) |

Interrupteur : `LLM_TOOLS=false` dans `.env` pour répondre sans outil. Le stub et Gemini ne
choisissent pas d'outils : ils répondent avec les seuls extraits.

## 18/11 — Passif déclaré : total par nature et principaux créanciers

Pas d'outils génériques (somme, max, moyenne sur une colonne) : `somme(baux.loyer_annuel_ht)`
donne 734 700 €, faux, parce que la colonne porte le loyer initial et pas l'avenant. Les
agrégats utiles à un AJ sont ajoutés **dans** `lister_creances`, avec la règle métier fixée par
le code :

- **total par nature** (privilégiée, chirographaire, nantie), chacun rattaché à ses propres
  pièces : l'ordre de paiement des créanciers en dépend ;
- **principaux créanciers** (trois), les déclarations d'un même créancier additionnées
  (URSSAF : 1 284 516,40 + 96 233,15 = 1 380 749,55 €) ; rien quand la liste les donne déjà tous.

**Confrontation aux pièces, encore.** Les natures de la table correspondent aux déclarations,
mais la Banque Lys & Deûle déclare « à titre privilégié (créance assortie d'un nantissement) »
quand la table la range en « nantie », à part des « privilégiées ». Une question sur le passif
privilégié oublierait ses 7,97 M€. Le libellé le dit maintenant : « nantie (garantie par un
nantissement, déclarée à titre privilégié) ».

Jeu de questions métier, `eval/metier.yaml` (`make eval SET=eval/metier.yaml`), montants et
natures vérifiés dans les déclarations. Mesure (`openai/gpt-oss-20b`, juge exact) :

| Question | Justesse | Commentaire |
|---|---|---|
| M1 (principaux créanciers de Camaïeu) | 1,00 | ordre, montants, URSSAF additionnée, 4 bonnes sources |
| M2 (créances de Go Sport par nature) | 0,67 | totaux par nature justes, total général omis |
| B7, C11 (contrôles) | 1,00 | pas de régression |

Au passage : gpt-oss écrit les intervalles de citations avec un tiret insécable (« Extraits
9‑13 ») ; la lecture des citations ne les reconnaissait pas et laissait « [5]‑13 » dans le
texte. Corrigé.

## 18/11 — Aperçu des pièces citées

Un clic sur une source ouvre la pièce dans un panneau à droite de la conversation, à la page
citée, avec un bouton par page citée et « Télécharger ». Une barre sépare les deux panneaux : on
la fait glisser (ou flèches du clavier, double clic pour revenir au milieu), entre 25 et 75 %,
et la largeur choisie est retenue dans le navigateur. C'est le geste quotidien de l'AJ : vérifier sur pièce, en un
clic, le chiffre que l'assistant avance, sans quitter la conversation. La limite du README
« pas d'aperçu des pièces » est levée.

Côté back, rien à changer : `GET /documents/:id/file` sert déjà le PDF, seulement si la pièce
appartient à l'étude (une pièce d'Orpea demandée par l'étude A répond 404). Côté front, le PDF
est récupéré avec l'en-tête d'authentification puis affiché dans la visionneuse du navigateur ;
l'adresse locale est libérée à la fermeture.

Vérifié dans le navigateur : « Quel était le loyer du lot 12 avant l'avenant ? », posée depuis
l'accueil, cite l'avenant ; un clic l'ouvre sur « ramené de 98 400,00 € à 84 000,00 € ».

## 18/11 — Aperçu dans la page d'un dossier

L'aperçu ne sert pas qu'à l'assistant : dans la carte « Documents du dossier », un clic sur le
nom d'une pièce (ou « Aperçu » dans son menu) l'ouvre en grande fenêtre, et les documents
générés aussi. Une seule visionneuse pour les deux formats : les pièces (PDF) dans la
visionneuse du navigateur, les documents générés (Markdown) mis en forme, titres et tableaux
compris, plutôt qu'en texte brut.

## 18/11 — La fiche du dossier dans l'invite

La limite « sans contexte sur le dossier » est levée : l'invite donne, pour chaque dossier
consulté, sa fiche tirée de la plateforme (débiteur, procédure, tribunal, dates d'ouverture et de
publication au BODACC, répertoire). Une question comme « devant quel tribunal ? » ne dépend plus
des passages retrouvés.

La fiche n'est pas une pièce : le LLM cite « (fiche du dossier) » pour une information qui en
vient. Une réponse tirée de la seule fiche n'a ni pièce en source ni indice (rien à vérifier
contre une pièce), au lieu d'afficher par défaut toutes les pièces lues.

Mesure (`openai/gpt-oss-20b`) : « Devant quel tribunal la procédure de Camaïeu est-elle suivie,
et de quelle procédure s'agit-il ? », depuis l'accueil, répond juste en citant les pièces (les
deux BODACC, la requête) plutôt que la fiche, et retrace l'ouverture en redressement puis la
conversion en liquidation. Contrôles B6, B10, C15 à 1,00.

## 18/11 — Historique des conversations

L'assistant s'ouvre en plein écran, comme un espace de travail : l'historique toujours
ouvert à gauche (avec « Nouvelle conversation »), la conversation au centre, la pièce citée à
droite quand on ouvre une source ; les deux séparations se redimensionnent, et un bouton en
haut à gauche quitte l'assistant. L'historique liste les conversations précédentes de
l'utilisateur : celles du dossier ouvert, ou celles du
portefeuille depuis l'accueil. Le titre est la première question, la date la dernière
activité ; un clic rouvre la conversation avec ses réponses et ses sources (et reprend
l'attente si une réponse est encore en cours). La liste se recharge quand une conversation
est créée ou qu'une réponse arrive.

Côté back, une route `GET /chats?dossier_id=` (sans `dossier_id` : le portefeuille), filtrée
sur l'étude **et** l'utilisateur, comme les autres routes de conversation : un collègue ne voit
pas l'historique d'un autre ; un dossier d'une autre étude répond 404. Seules les
conversations où une question a été posée sont listées, 50 au plus.

Reste de la limite du README : l'historique est affiché, mais chaque question part toujours
seule à l'IA. Une question de suite (« et pour Go Sport ? ») n'a pas le contexte des échanges
précédents.

## 18/11 — Analyse de la portée : un dossier, quelques dossiers, tout le portefeuille

« Liste les créances par dossier » doit couvrir **tous** les dossiers, mais le vote des dossiers
n'en retient que trois au plus : il est fait pour chercher dans le texte des pièces, pas pour
une question d'agrégat. Une première idée (les deux voies, pièces et données, toujours lancées
en parallèle) mélangeait les passages de trois dossiers au tableau de tout le portefeuille.
Retenu : **analyser d'abord la portée de la question**.

- **Dossier nommé ou page de dossier** (décidé par le code) : le pipeline du dossier, inchangé.
- **Sinon**, un appel court au LLM, sur la question seule, choisit les outils ; choisir un outil
  de portefeuille fait de la question une **question de portefeuille** : le rédacteur ne reçoit
  que les données de tous les dossiers, et les mots absents sont vérifiés sur tout le
  portefeuille.
- **Repli** : un outil de portefeuille qui ne renvoie rien ramène au vote des dossiers. L'abstention
  fixe n'intervient plus que si aucun dossier ne passe le plancher et qu'aucun outil de
  portefeuille ne répond.

Quatre outils de portefeuille, en SQL sur tous les dossiers actifs de l'étude, l'étude imposée
par le code : `creances_du_portefeuille` (chaque déclaration, puis un total par dossier et par
nature ; filtres créancier, nature, montant), `dossiers_du_portefeuille` (procédure, tribunal,
dates, pièces), `declarations_hors_delai` (après le délai de droit commun, « à vérifier »),
`pieces_manquantes` (dossiers sans pièce d'un type). Au-delà de 50 lignes, des totaux. La liste
des dossiers et les pièces manquantes viennent de la plateforme, pas d'une pièce : citables,
jamais affichées comme source.

Vérifié en SQL avant d'écrire les réponses attendues : une seule déclaration tardive, la
complémentaire de l'URSSAF dans Camaïeu (14/10/2022, délai au 10/10/2022) ; ni Camaïeu ni Go
Sport n'ont d'état du passif.

Mesures (`openai/gpt-oss-20b`) :

- **Décisions de l'analyseur**, deux passes, onze questions depuis l'accueil : les questions de
  portefeuille choisissent le bon outil avec les bons filtres (`procedure:
  liquidation_judiciaire`, `type_piece: etat_du_passif`, `creancier: URSSAF`) ; prix de cession
  et passif d'Orpea : aucun outil. Pimkie a une fois déclenché `creances_du_portefeuille`
  filtré sur « Pimkie » : aucune ligne, donc repli sur le pipeline normal, qui s'abstient.
- **Un bug trouvé ainsi** : gpt-oss remplit les filtres facultatifs de `null` ; le schéma ne
  l'autorisant pas, Groq refusait tout l'appel (400) et « Liste les créances par dossier »
  n'appelait aucun outil. Filtres facultatifs nullables : la question appelle l'outil sur deux
  passes.
- **Jeu `eval/portefeuille.yaml`** (`make eval SET=eval/portefeuille.yaml`), six questions dont
  une posée par l'étude B : **6 sur 6 à 1,00** (justesse, sources, cloisonnement), chacune avec
  le bon outil.
- **Robustesse** : le quota journalier du 20b s'est épuisé pendant la mesure des pièges. Les
  abstentions sans LLM (C15b, P4) échouaient alors, puisque l'analyse passe désormais avant.
  Correction : une analyse en panne est ignorée, la réponse continue sans outil. Vérifié avec
  le quota épuisé : C15b et P4 reviennent à 1,00.
- **Rejoués** une fois le quota du 20b reconstitué : pièges P1 à P4 (`eval/pieges.yaml`) et B6,
  B7 tous à **1,00** (justesse, abstention, sources, cloisonnement). L'analyse de la portée ne
  dégrade ni les abstentions ni les questions hors dossier.

## 18/11 — Mesure finale : éval complète

Le code final (outils métier, fiche du dossier, analyse de la portée), dans les mêmes conditions
que les deux mesures précédentes : `openai/gpt-oss-20b`, voyage-4-lite, juge exact, 19
questions, une passe.

| Mesure | Départ | « Après » | Final |
|---|---|---|---|
| justesse | 0,57 | 0,75 | **0,90** |
| sources_precision | 0,59 | 0,94 | 0,94 |
| sources_rappel | 0,85 | 0,84 | **0,92** |
| abstention | 0,17 | 1,00 | 1,00 |
| cloisonnement | 1,00 | 1,00 | 1,00 |

- **Gagné depuis la mesure « après »** : A3 (0,22 → 1,00) et B9 (0 → 1,00), les loyers calculés
  en SQL avec l'avenant appliqué ; C13 revient à 1,00 au contrôle exact ; le rappel de A1 et
  de C11 remonte de 0,50 à 1,00.
- **Aucune question en recul.**
- **Restent partielles**, pour des raisons déjà connues : A1 (0,86, stable depuis le départ),
  A2b (0, page scannée, l'assistant s'abstient), A4 (0,67, liste au-delà des 8 passages, sans
  table), C14 (0,50, juste mais incomplète, variable d'une passe à l'autre).

## 18/11 — Rappel de la recherche : le LLM a-t-il reçu le fait ?

L'éval note la réponse, pas la recherche : un fait absent de la réponse peut n'avoir jamais été
donné au LLM, ou lui avoir été donné sans qu'il s'en serve. Les deux ne se corrigent pas au même
endroit (découpage, passages voisins d'un côté ; consigne ou vérificateur de l'autre). `make rappel` le mesure sans LLM ni quota Groq : chaque élément attendu est cherché
dans les passages envoyés au LLM, par le code même de la réponse (`rechercher`, sorti de
`answer_question` sans changer son comportement), puis, s'il n'y est pas, dans l'index : passage
voisin, plus bas dans la recherche (avec son rang), autre dossier, coupé entre deux passages, ou
absent. Les passages seulement : les outils et la fiche passent par l'analyse du LLM.

Sur `preparation.yaml`, croisé avec les réponses de la mesure finale :

| | Dans la réponse | Pas dans la réponse |
|---|---|---|
| Envoyé au LLM (47 sur 58, 81 %) | 44 | **3 : reçus, pas utilisés** |
| Non envoyé | 8 (A3 et B9, par les outils) | **3 : jamais reçus** |

- **Jamais reçus** : le court terme de A1 (220,3 M€) et les 41 salariés de C14 sont dans le
  passage **voisin** d'un passage envoyé, aux rangs 10 et 11 ; A2b est sur une page scannée.
- **Reçus, pas utilisés** : la ligne Outdoor Dauphiné de A4 (envoyée au rang 4) et les 64
  salariés de C14. Ma première lecture d'A4 (« la ligne n'a pas été retrouvée ») était fausse :
  elle a été retrouvée, mais c'est une ligne de tableau orpheline, sans en-tête ni titre, que le
  LLM n'a pas prise pour une offre.
- **Les listes** (A3 : 7 loyers sur 9 hors des 8 passages, aux rangs 15 à 29) sont couvertes par
  les outils SQL.

Ce qui en découle pour la suite :

- **D'abord, découper selon la structure des pièces** : chaque passage porte le titre de sa pièce
  et de sa section, et un tableau reste entier avec son en-tête. Une ligne comme celle d'Outdoor
  Dauphiné serait alors mieux classée, et lue comme une offre.
- **Ensuite, joindre les passages voisins** : le court terme de A1 et les 41 salariés de C14 sont
  juste après un passage envoyé.

## 18/11 — Audit du découpage

Avant de changer le découpage, le mesurer sur tout le corpus, pas sur l'éval. `make audit` lit
les 47 PDF, les découpe avec le découpeur de l'indexation et compte ce qui casse une unité
d'information, sans vecteur ni base (8 secondes, aucun appel) : on peut itérer sur le découpage
autant qu'il faut et ne réindexer qu'une fois.

| Contrôle | Découpage d'origine | Sans filigrane | Coupé en fin de phrase | Tableaux entiers | Titres |
|---|---|---|---|---|---|
| Lignes de tableau coupées | 5 sur 164 | 5 | 5 | **0** | 0 |
| Lignes de tableau sans leur en-tête | 15 sur 164 | 6 | 7 | **0** | 0 |
| Coupures dans une phrase ou un mot | 14 sur 112 frontières | 12 sur 109 | **4 sur 104** | 3 sur 108 | 3 |
| Passages sans titre de pièce ni de section | 51 sur 159 | 45 sur 156 | 41 sur 151 | 46 sur 155 | **0** |
| Passages pollués par le filigrane | 87 sur 159 | **0** | 0 | 0 | 0 |
| Mots perdus | 11 | **0** | 0 | 0 | 0 |
| Pages avec une image (texte non lu) | 6 sur 65 | 6 | 6 | 6 | 6 |

- **Le filigrane** était extrait avec le texte dans 87 passages sur 159 : lu par position, le
  texte en diagonale glissait ses lettres dans les lignes qu'il traverse (« 1 650test000 € ») et
  faisait perdre 11 mots. Les lignes sont maintenant reconstruites à partir des mots, sans ceux du
  texte incliné ni du bandeau répété en haut de page. Le bas de page est gardé : il porte la date
  de publication au BODACC (« annonce publiée le 10/08/2022 »), qui fixe le délai de déclaration.
  Dans un vrai corpus, ce sont les tampons, les en-têtes et les numéros de page.
- **Les coupures dans un mot** venaient de la fenêtre glissante des paragraphes de plus de 700
  caractères : « l'état récapitu | -part des charges », dans tous les baux. Un paragraphe trop
  long est maintenant coupé entre ses phrases (pas après « art. L. » ni « M. »), une phrase trop
  longue entre ses mots, avec une reprise ; jamais dans un mot. Il en reste 3 : des phrases à
  cheval sur deux pages (un passage appartient à une seule page, pour citer « p. N »).
- **Les tableaux** étaient lus par lignes de la page : le texte d'une cellule sur deux lignes se
  mêlait à celui des cellules voisines (« Intersport France, avec Al- 72 magasins, 35 M€ … Mana
  pour l'international siège et marque »), et un tableau long était coupé n'importe où. Ils sont
  maintenant lus cellule par cellule, une ligne de texte par ligne du tableau (« Outdoor Dauphiné
  Partenaires SAS | 1 magasin et stock | 780 000 € | 18 salariés ») ; un tableau trop long est
  coupé entre ses lignes, chaque morceau sous l'en-tête. Limite de la mesure : l'audit repère les
  tableaux comme le découpage (les traits de la page) ; un tableau sans traits lui échappe aux
  deux.
- **Les titres** : une ligne en gras plus grande que le texte courant est un titre (15 pt la
  pièce, 12 la section, 10,5 la sous-section). Chaque passage commence par son contexte, « Rapport
  du mandataire judiciaire sur les offres de reprise › 3. Les offres reçues », sans répéter un
  titre qui l'ouvre déjà ; le contexte passe d'une page à la suivante ; un titre n'est jamais
  laissé en fin de passage, loin de son texte. Avec ce préfixe, l'audit des coupures lisait une
  majuscule en tête de chaque passage et ne voyait plus les 3 phrases à cheval sur deux pages : il
  juge maintenant la coupure sur le texte qui suit le contexte.
- **Les pages avec une image** sont les tableaux d'amortissement scannés (A2b).
- L'index livré n'est pas encore refait : il le sera une fois, le découpage terminé.

## 18/11 — OCR des pages scannées, derrière un interrupteur

Six pages du corpus sont des images sans texte (tableaux d'amortissement, bilan) : rien n'en
était indexé, d'où l'abstention de A2b. L'OCR se branche à un seul endroit, la lecture d'une page
(`page_blocs`) : l'indexation et l'audit en profitent, et l'indice de vérification lit le texte
des extraits, OCR compris.

- **Interrupteur** `OCR_PROVIDER=aucun|gemini` dans `.env`, `aucun` par défaut ; `OCR_MODEL` vide
  prend le modèle de Gemini comme LLM. Une interface `OcrProvider` : un OCR local ou un autre
  fournisseur s'ajoute sans toucher au reste.
- **Une image sans texte par-dessus** est rendue en PNG (200 dpi) et lue ; la consigne demande
  une transcription fidèle, tableaux en lignes « cellule | cellule ». Le texte rentre dans le
  découpage comme celui d'une page : un tableau lu par OCR garde son en-tête dans chaque morceau.
- **Chaque passage lu par OCR le dit** : « Texte lu par OCR sur une image (page scannée) : à
  vérifier sur la pièce. »
- **Cache disque** (`.cache/ocr.sqlite`, clé : fournisseur, modèle, version de la consigne,
  image) : une image n'est lue qu'une fois ; réindexer ou relancer l'audit ne rappelle pas
  Gemini. Six appels en tout, environ une minute.

Vérifié contre les données qui ont servi à générer les images : **516 montants et dates sur 516**
lus à l'identique, aucun en trop. La ligne de A2b (« 9 | 15/01/2023 | 638 515,88 € | 44 229,29 €
… ») est maintenant dans un passage, sous son en-tête. Audit : pages avec une image non lue 6 → 0
(173 passages au lieu de 155).

Limites : ces scans sont propres (tableaux générés, léger bruit) ; une vraie photocopie de
travers, manuscrite ou tamponnée lira moins bien, d'où la mention « à vérifier » et la vérification
chiffre à chiffre. Sur le palier gratuit, Google peut se servir des images envoyées : acceptable
pour ce corpus fictif, pas pour de vraies pièces (palier payant sans réutilisation, ou OCR local).

## 18/11 — Index refait : mesure

Réindexé une fois, le découpage terminé : 173 passages (OCR compris), vecteurs Voyage et Gemini
recalculés. Mêmes conditions que les mesures précédentes (`openai/gpt-oss-20b`, juge exact, 19
questions, une passe).

| Mesure | Départ | Mesure finale | Index refait |
|---|---|---|---|
| justesse | 0,57 | 0,90 | **0,98** |
| sources_precision | 0,59 | 0,94 | 0,97 |
| sources_rappel | 0,85 | 0,92 | **1,00** |
| abstention | 0,17 | 1,00 | 1,00 |
| cloisonnement | 1,00 | 1,00 | 1,00 |

- **A2b** 0 → 1,00 : l'intérêt de l'échéance du 15/01/2023, lu par OCR sur le tableau scanné.
- **A4** 0,67 → 1,00 : la ligne Outdoor Dauphiné, maintenant sous l'en-tête de son tableau, est
  reprise dans la réponse.
- **C14** 0,50 → 1,00 : les 41 et 64 salariés, et les conditions des deux offres.
- **A1** 0,86 → 0,71, à lire : la réponse écrit « Cyber‑attaque » (le contrôle exact attend
  « cyberattaque »), et pour le court terme elle dit ne pas trouver l'information au lieu de
  donner, comme avant, les prêts bancaires à sa place. Le 220,3 M€ reste hors des 8 passages
  (rang 13, passage voisin d'un passage envoyé).
- **C14, précision des sources 0,43** : la réponse est juste mais ne cite aucun extrait ; le repli
  affiche alors toutes les pièces lues, déclarations de créance comprises.
- Pièges P1 à P4 et choix du dossier (B6, B7, C15, C15b) : 1,00, le plancher de 0,40 tient avec
  le contexte en tête des passages.
- **Jeu portefeuille rejoué : F6 notée 0, cloisonnement compris, à tort.** La réponse de l'étude B
  liste l'état du passif d'Orpea, où figure l'URSSAF d'Île-de-France, un créancier d'Orpea ; or
  j'avais interdit le mot « URSSAF » en pensant à celles de l'étude A. L'attente vise maintenant
  ce qui serait une fuite (URSSAF Nord-Pas-de-Calais et Rhône-Alpes, leurs montants), et l'état
  du passif et le compte rendu sont des sources acceptées. Même réponse : 1,00 ; jeu portefeuille
  6 sur 6.

Rappel de la recherche, croisé avec ces réponses : 1 élément reçu et pas utilisé (au lieu de 3),
1 jamais reçu (au lieu de 3). Deux reculs de la recherche, rattrapés par les outils SQL : pour A2,
sept des huit passages envoyés sont des morceaux des deux tableaux d'amortissement (même
contexte, même en-tête, vecteurs presque identiques) et le contrat Lys & Deûle sort ; pour A3c,
de petits passages de fin de bail (« Article 9 › Fait à Roubaix… ») se classent haut grâce à leur
contexte. Dans les deux cas, une même pièce prend plusieurs places : piste suivante, limiter le
nombre de passages d'une même pièce parmi les 8.

## 18/11 — Seuils du choix du dossier, remesurés après la réindexation

Les seuils du choix du dossier sont étalonnés sur les scores de l'index. Le contexte ajouté en
tête des passages change ces scores : je les ai remesurés, sans LLM, sur les 23 questions posées
hors dossier.

| | Avant la réindexation | Après |
|---|---|---|
| Bonnes réponses, score le plus bas | 0,464 | 0,454 |
| Question sans dossier (Orpea vu de l'étude A) | 0,343 | 0,347 |
| Écart, un seul dossier attendu (le plus faible) | 0,104 | 0,042 (A5) |
| Écart, deux dossiers attendus (B7) | 0,039 | 0,012 |

- **Le plancher de 0,40 tient**, avec une marge d'environ 0,05 de chaque côté. B8 passe dessous
  à raison : elle porte sur une indemnité qui n'existe pas dans les pièces.
- **L'écart s'est resserré** : le contexte en tête des passages rapproche les scores des
  dossiers. Posée depuis l'accueil, A5 garderait deux dossiers au lieu d'un.
- **Je le garde à 0,07.** Un écart vers 0,03 séparerait encore A5 de B7, mais avec une marge
  d'environ 0,01, réglée sur un seul exemple de question à deux dossiers. Et les erreurs n'ont pas
  le même coût : garder un dossier de trop partage les 8 passages, en perdre un donne une réponse
  à moitié.
- **Limite** : un seul exemple de question à deux dossiers ne suffit pas pour étalonner l'écart ;
  il faudrait d'abord ajouter des questions de ce type.

## Pistes pour la suite : vérifier l'ancrage des réponses

L'indice actuel ne contrôle que les montants et les dates : une réponse sans chiffre (« quels
baux sont sous-loués, et à qui ? ») n'a pas d'indice, et aucune mesure automatique ne prouve
qu'une réponse est juste. Ce qu'on peut mesurer honnêtement, c'est l'**ancrage** : chaque
affirmation est-elle appuyée par la pièce qu'elle cite ?

- **Ancrage par affirmation, sans LLM.** Découper la réponse en affirmations (phrase, ligne de
  tableau) ; pour chacune, ses nombres doivent tous figurer dans l'extrait cité, et la plupart
  de ses mots porteurs de sens ; afficher « N affirmations appuyées sur M » et signaler les
  autres. Sur « baux sous-loués » : 3 lignes appuyées, et la phrase finale sur le lot 21 sans
  source citée, à vérifier. Limites : la négation n'est pas vue, et « appuyée » ne veut pas dire
  « à jour ».
- **Un second LLM vérificateur, qui donne l'indice de confiance** (fait le 19/11, voir plus bas). Il reçoit
  la réponse et les extraits qu'elle cite, découpe lui-même la réponse en affirmations et dit
  lesquelles les extraits confirment. Il renvoie la liste des affirmations avec leur verdict
  (JSON) ; le code calcule l'indice (confirmées / total), pour qu'une erreur de calcul du LLM
  ne fausse pas le score. Toute réponse a alors un indice, chiffres ou non. C'est le seul
  contrôle sémantique (négation, reformulation).
  - Il ne bloque jamais une réponse : sortie illisible ou quota atteint, et l'indice revient au
    contrôle des chiffres ; un interrupteur dans `.env` pour s'en passer.
  - Coût : un appel de plus par réponse, environ 1 000 à 2 000 jetons (seuls les extraits
    cités, pas les 8 passages).
  - Un modèle différent du rédacteur serait plus indépendant : deux appels au même modèle
    font souvent les mêmes erreurs.
  - À mesurer avant de s'y fier : sur des réponses justes, et sur des réponses où une erreur
    est glissée exprès (un montant ou un nom changé). S'il ne la repère pas, il ne sert à rien.

## 19/11 — Second LLM vérificateur, derrière un interrupteur

L'indice des chiffres ne voit pas une erreur d'attribution : il notait 1,00 la réponse qui donnait
« 64 salariés » à l'offre initiale de Sportéa, et ne notait pas une réponse sans chiffre. Avec
`VERIFICATEUR=gemini` dans `.env` (`aucun` par défaut), un second LLM juge chaque réponse qui cite
des pièces.

- **Ce qu'il reçoit** : la réponse et les seuls extraits qu'elle cite, sous les numéros [n] de ses
  sources. Il la découpe en affirmations et dit, pour chacune, « confirmée », « contredite » ou
  « non trouvée ». Un calcul de l'assistant (un total, un écart) n'est confirmé que si son
  résultat figure dans un extrait : il ne refait pas le calcul.
- **Le code compte et garde le dernier mot sur les chiffres** : l'indice est la part des
  affirmations confirmées ; une affirmation dont un montant ou une date manque dans les extraits
  qu'elle cite ne peut pas être confirmée.
- **Il ne bloque jamais une réponse** : quota, erreur du fournisseur ou JSON illisible, et la
  réponse garde l'indice des chiffres.
- **Gemini, pas le modèle qui rédige** : un autre modèle fait moins souvent les mêmes erreurs, et
  le quota par minute de Groq reste à la rédaction. Il passe par l'interface LLM ordinaire : Groq
  ou un autre fournisseur conviennent aussi (`VERIFICATEUR_MODEL`).
- **Dans l'interface** : « N affirmations appuyées sur M », puis les affirmations à vérifier
  (contredites, non trouvées) avec leur explication, chaque renvoi [n] ouvrant la pièce citée ;
  les confirmées sont repliées. Le détail est enregistré avec le message (colonne
  `verification`, migration `20261119000001`) et décrit dans `backend/API.md`.

Mesure (`make verificateur`, sur les réponses justes de l'éval complète du 18/11 au soir, sans
Groq) : chaque réponse est jugée telle quelle, puis avec une erreur glissée (premier montant
changé ; pour C14, les 41 et 64 salariés des deux offres échangés).

| | Résultat |
|---|---|
| Fausses alertes (affirmation « contredite » dans une réponse juste) | **0** sur 15 réponses |
| Erreurs glissées repérées | **10 sur 11**, dont l'échange des salariés de C14 |
| … sur les réponses tirées des passages | **7 sur 7** |

Limites :
- la mesure reconstitue les passages cités, pas les extraits des outils SQL : pour A2, A3, A3c et
  B9, les réponses justes ont peu d'affirmations confirmées et l'erreur manquée (A3c) n'est pas
  significative ;
- un calcul de l'assistant (« +1 magasin », un écart) sort « non trouvé » : c'est voulu, l'AJ le
  vérifie, mais la liste peut s'allonger sur une réponse qui compare ;
- un appel de plus par réponse (2 à 5 secondes) ; un premier essai réel, de bout en bout, a jugé
  C14 « 16 affirmations appuyées sur 22 », les 6 autres étant les écarts calculés.

## 19/11 — Boucle d'appels d'outils : mesure avant et après

Jeu privé multi-étapes (6 questions en plusieurs étapes, non publié), `openai/gpt-oss-20b`,
voyage-4-lite, juge exact, une passe.

Ce qui a été fait :
- Cinq outils (`app/tools/agent.py`) : `fiche_dossier`, `rechercher`, `lire_page`,
  `total_creances`, `calculer_delai`. Étude imposée par le code, dossier choisi dans une liste
  fermée ; totaux, date limite (publication au BODACC + deux mois, art. R. 622-24) et jours
  écoulés calculés par le code, jamais par le LLM.
- Une boucle sur Groq (`GroqProvider.boucle_outils`) : le modèle voit le résultat d'un outil
  avant de choisir le suivant, quatre tours au plus ; un résultat renvoyé au modèle est tronqué
  à 3 000 caractères (quota de 8 000 jetons par minute). La réponse reste rédigée en un seul
  appel : citations, indice et vérificateur inchangés.
- Chaque appel est tracé : `outil=… arguments=… duree_ms=… resultat=ok|erreur`, puis une ligne
  par réponse `outils proposés=… tours=… appelés=…`.

| Question | Avant | Après | Ce que disent les traces |
|---|---|---|---|
| D1 | 1,00 | 1,00 | `total_creances` puis `calculer_delai` : 3 tours, la boucle enchaîne |
| D2 | 1,00 | 0,50 | `calculer_delai` appelé ; la réponse donne la date limite mais omet la date de la déclaration (02/03/2023) |
| D3 | 1,00 | 1,00 | `rechercher` ; précision des sources 0,67 → 1,00 |
| D4 | 0,50 | 0,50 | `lister_baux` : six baux du dossier, le modèle additionne tout au lieu des trois du bailleur |
| D5 | 1,00 | 0,33 | aucun outil appelé (1 tour, 12 outils au menu) : la réponse oublie la déclaration complémentaire |
| D6 | 0,50 | 1,00 | `lister_prets` puis `rechercher` (tableau d'amortissement) : 31 échéances |
| **justesse** | **0,83** | **0,72** | |
| précision des sources | 0,87 | 0,93 | |
| rappel des sources | 1,00 | 0,94 | |
| cloisonnement | 1,00 | 1,00 | |

Les durées baissent (D2 : 198 s → 47 s ; avant, l'éval précédente tournait en même temps sur le
même quota, la comparaison des durées n'est donc pas propre).

Lecture : la boucle fonctionne quand le modèle l'engage (D1, D6), mais le score baisse, à cause
de D5 surtout. Hors dossier, le menu passe à 12 outils et la consigne de la boucle finit par
« réponds seulement « fini » » : au premier tour, le modèle s'arrête sans rien appeler, là où
l'ancien choix en un appel prenait `creances_du_portefeuille`. Six questions et une passe : un
écart d'une question vaut 0,08 à 0,11, D2 relève de la rédaction plus que de la boucle.

La suite, dans l'ordre :
1. D5 : au premier tour hors dossier, imposer un appel (`tool_choice="required"`) quand la
   question porte sur plusieurs dossiers, ou alléger le menu (les outils de portefeuille et
   `total_creances` se recouvrent) ; mesurer sur `--ids D5` puis sur le jeu de portefeuille.
2. D4 : un filtre `bailleur` sur `lister_baux`, total calculé par le code.
3. Régression : `make eval-rapide` et le jeu de préparation, pour vérifier que la boucle ne
   coûte rien aux 19 questions déjà justes ; trois passes sur le jeu multi-étapes pour séparer le bruit.

## 07/12 — Corpus régénéré : mesure avant et après

Le filigrane des pièces est réduit à « DOCUMENT FICTIF » et la mention en bas de page devient
« projet de démonstration » : les 47 PDF sont régénérés (`make corpus`), les deux index refaits
avec les vecteurs Voyage et Gemini (156 passages pour le premier commit, 175 pour le code
actuel : l'OCR des pages scannées a relu un peu différemment, 173 avant). Mêmes conditions que
les mesures précédentes : `openai/gpt-oss-20b`, voyage-4-lite, juge exact, 19 questions, une
passe, sans second LLM vérificateur.

| Mesure | Premier commit | Code actuel |
|---|---|---|
| justesse | 0,60 | **0,94** |
| sources_precision | 0,60 | **0,95** |
| sources_rappel | 0,85 | **0,97** |
| abstention | 0,17 | **1,00** |
| cloisonnement | 1,00 | 1,00 |

Le départ bouge peu (0,57 → 0,60). L'arrivée perd 0,04 par rapport au 18/11 (0,98), mesuré
avant la boucle d'appels d'outils et sur l'ancien index : B7 et C11 tombent à 0,50 et y restent
en les rejouant (`--ids B7,C11`), ce n'est donc pas du bruit. A1 garde sa justesse (0,86) mais
cite trop de pièces (précision 0,29). Prochaine étape : rejouer B7 et C11 avec `LLM_TOOLS=false`
pour séparer l'effet de la boucle de celui de l'index.
