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
