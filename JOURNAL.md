# Journal de travail

Décisions, mesures et constats, dans l'ordre. Les scores ne se comparent qu'avec le même modèle
et le même juge ; chaque mesure dit lesquels.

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
