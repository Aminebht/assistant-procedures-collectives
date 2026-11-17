# Assistant procédures collectives

Une plateforme simplifiée pour les administrateurs et mandataires judiciaires (procédures
collectives). On y trouve deux études, trois dossiers, une cinquantaine de pièces en PDF, et un
**assistant** qui répond aux questions sur les pièces d'un dossier.

Toutes les pièces portent le filigrane « DOCUMENT FICTIF ». Les faits publics qu'elles reprennent
sont listés, avec leurs sources, dans [corpus/SOURCES.md](corpus/SOURCES.md).

## Prochaine étape

**Rendre l'assistant utilisable hors dossier.** Aujourd'hui, il ne vit que dans la page d'un
dossier. L'AJ veut pouvoir interroger tout son portefeuille depuis l'accueil, y compris avec une
question qui ne nomme pas le dossier : l'assistant doit alors retrouver le bon.

Chaque changement se mesure avec `make eval`, avant et après. L'assistant a aussi des limites
connues (voir plus bas), et la plateforme aussi.

## Installation

Il faut **Docker**, **Node 22.9+** et **uv** (qui installe Python 3.12 tout seul).

```bash
git clone <ce dépôt> && cd assistant-procedures-collectives
cp .env.example .env      # puis colle tes clés Groq et Voyage AI (voir « Clés et quotas »)
make install
make check
make dev
```

`make dev` démarre Postgres et Qdrant dans Docker, applique les migrations et le seed, restaure la
base vectorielle déjà calculée (`corpus/qdrant/pieces.snapshot`), puis lance les trois services :

| Service | Adresse | Dossier |
|---|---|---|
| Front (React) | http://localhost:5173 | `frontend/` |
| Back (Express) | http://localhost:4000 | `backend/` |
| IA (FastAPI) | http://localhost:8100 | `ai-backend/` |

Comptes de test :

| E-mail | Mot de passe | Étude | Dossiers |
|---|---|---|---|
| `aj.martin@etude-a.test` | `motdepasse-a` | Étude A | Camaïeu, Go Sport |
| `aj.durand@etude-b.test` | `motdepasse-b` | Étude B | Orpea |

Sous Windows, passe par WSL 2 (les scripts sont en bash).

## Clés et quotas

L'assistant utilise deux services, chacun avec une clé gratuite (chez Voyage, une carte est
recommandée, sans rien payer : voir plus bas) :

- **Groq** fait tourner le LLM (`openai/gpt-oss-120b` par défaut) ;
- **Voyage AI** calcule les embeddings des questions (`EMBEDDING_PROVIDER=voyage`, le défaut).
  **Gemini** est possible à la place (`EMBEDDING_PROVIDER=gemini`) : la base livrée contient
  les vecteurs des pièces pour les deux, changer ne demande pas de réindexer.

Les pièces sont déjà vectorisées : en usage normal, seules les questions passent par le service
d'embeddings.

Sans clé, tout fonctionne en mode `stub` (`LLM_PROVIDER=stub`) : l'assistant recopie l'extrait le
plus proche, sans LLM, et la recherche est lexicale.

### Groq (LLM)

1. Va sur [console.groq.com](https://console.groq.com) et connecte-toi (Google, GitHub ou e-mail).
2. Ouvre [API Keys](https://console.groq.com/keys), clique sur **Create API Key**, donne-lui un nom.
3. Copie la clé (elle commence par `gsk_`, et ne s'affiche qu'une fois) dans `.env` :
   `GROQ_API_KEY=gsk_...`

### Voyage AI (embeddings)

1. Va sur [dashboard.voyageai.com](https://dashboard.voyageai.com) et crée un compte.
2. Ouvre **API keys**, clique sur **Create new secret key**.
3. Copie la clé (elle commence par `pa-`) dans `.env` : `VOYAGE_API_KEY=pa-...`

**Sans moyen de paiement, Voyage est limité à 3 requêtes par minute**, et chaque question neuve
en coûte une. Deux choses le rendent supportable :

- le code espace lui-même les appels (`VOYAGE_RPM=3`) : au-delà de 3 questions neuves par
  minute, une réponse attend son tour, une minute au plus ;
- **les embeddings des questions sont gardés sur disque** (`.cache/embeddings-questions.sqlite`,
  `EMBEDDING_CACHE` dans `.env`) : une question déjà posée, avec le même modèle, ne coûte plus
  d'appel. La première `make eval` attend Voyage ; les suivantes, sur les mêmes questions, non.

Mesuré le 03/11/2026, Voyage sans carte, `EVAL_MODEL=openai/gpt-oss-20b` : une première
`make eval` (19 questions, cache vide) prend **5 min 45 s**, la seconde **3 min 18 s** (plus aucun
appel à Voyage ; l'attente qui reste vient du quota par minute de Groq). Aucune réponse n'a
approché le délai de 200 s : la plus longue a pris 76 s.

Pour vérifier que Voyage répond, coupe le cache le temps d'une commande :
`make eval EVAL_ARGS="--ids A3b" EMBEDDING_CACHE=`.

**Recommandé : ajoute un moyen de paiement sur ton compte Voyage** (*Billing*). Sans carte, la
limite de 3 requêtes par minute ralentit fortement un assistant qui lance plusieurs recherches par
question : chaque recherche neuve attend son tour, et une passe d'éval prend alors plusieurs
minutes. Avec une carte, la limite monte nettement (2 000 requêtes par minute) et les 200 millions
de jetons offerts restent acquis. Ce projet en consomme une infime partie : en pratique, rien ne
sera facturé. Relève alors `VOYAGE_RPM` et `VOYAGE_TPM` dans `.env`.

Sans carte, l'autre voie est **Gemini** pour les embeddings (ci-dessous) : 100 requêtes par
minute, aucune carte, aucune réindexation.

### Gemini (facultatif)

1. Va sur [Google AI Studio](https://aistudio.google.com/apikey) et connecte-toi avec un compte
   Google.
2. Clique sur **Create API key**.
3. Copie la clé (elle commence par `AIza`) dans `.env` : `GEMINI_API_KEY=AIza...`, et passe
   `EMBEDDING_PROVIDER=gemini` (100 requêtes par minute, sans carte).

Relance ensuite `make check` : il vérifie que les clés sont là et que la base vectorielle contient
les vecteurs du modèle choisi.

### Les quotas

Mesurés le 02/11/2026 sur des comptes gratuits neufs (la ligne « Voyage, avec carte » vient de la
documentation de Voyage) :

| Service | Palier gratuit | Ce que ça donne ici |
|---|---|---|
| Groq, `openai/gpt-oss-120b` | 30 requêtes/min, 8 000 jetons/min, 1 000 requêtes et 200 000 jetons/jour | 2 000 à 3 500 jetons par question : 3 à 4 questions par minute ; voir « Budget de quota » |
| Groq, `openai/gpt-oss-20b` | **quota journalier distinct** de celui du 120b (limites exactes sur ta console) | un second budget pour la journée |
| Voyage, `voyage-4-lite`, sans carte | 3 requêtes/min, 10 000 jetons/min | l'assistant attend au-delà de 3 questions neuves par minute ; voir ci-dessous pour `make eval` |
| Voyage, avec carte | 2 000 requêtes/min, 16 millions de jetons/min | aucune attente |
| Gemini, `gemini-embedding-2` | 100 requêtes/min, **chaque texte d'un lot comptant pour une** ; le quota journalier n'est pas publié | aucune attente pour les questions ; réindexer le corpus (159 passages) prend un peu plus d'une minute |

Tes quotas exacts : [console.groq.com/settings/limits](https://console.groq.com/settings/limits),
[ai.dev/rate-limit](https://ai.dev/rate-limit) pour Gemini, le tableau de bord de Voyage. Le code
respecte ces limites avant chaque appel (`GROQ_RPM`, `GROQ_TPM`, `GEMINI_EMBED_RPM`,
`VOYAGE_RPM`, `VOYAGE_TPM` dans `.env`).

**Sur un 429** (trop de requêtes) :

- par minute : le code attend de lui-même (en-tête `retry-after` chez Groq, attente croissante
  chez Gemini et Voyage) et réessaie ; une réponse peut alors prendre une ou deux minutes ;
- par jour (le message dit « per day »), ou quand l'attente dépasserait le délai d'une réponse
  (200 s côté IA, 240 s côté back, `AI_TIMEOUT_MS`) : la réponse s'arrête avec le message
  **« Quota du fournisseur atteint, voir README »** dans l'interface, et le détail dans les
  journaux du back. Change de modèle (`LLM_MODEL`, voir plus bas), de fournisseur d'embeddings,
  ou repasse en `LLM_PROVIDER=stub` jusqu'au lendemain.

### Budget de quota

Le quota qui compte est celui des **jetons par jour de Groq : 200 000 sur `openai/gpt-oss-120b`**.

| Ce que tu lances | Jetons Groq, environ | Sur une journée de 120b |
|---|---|---|
| Une question dans un dossier | 2 000 à 2 500 | — |
| Une question sur tout le portefeuille (plusieurs dossiers dans l'invite) | 3 500 et plus | — |
| `make eval` (19 questions, juge exact) | 40 000 à 65 000 | **3 à 4 évals complètes** |
| `make eval-rapide` (5 questions) | 10 000 à 18 000 | une quinzaine |
| `make eval EVAL_ARGS="--juge llm"` | le double | à réserver à quelques questions |
| Un assistant qui appelle le LLM plusieurs fois par question | autant de fois plus | à mesurer avec `eval-rapide` |

Pour ne pas tomber à court :

- **itère avec `make eval-rapide`** ou `make eval EVAL_ARGS="--ids A3,B9"`, et garde l'éval
  complète pour mesurer un état « avant » et un état « après » ;
- **fais tourner les évals sur un modèle plus léger** : `make eval EVAL_MODEL=openai/gpt-oss-20b`
  (son quota journalier est séparé) ; l'interface garde `LLM_MODEL`. Deux scores ne se comparent
  que mesurés avec le même modèle : dis lequel dans tes commits ;
- pour changer de modèle partout, mets `LLM_MODEL=openai/gpt-oss-20b` dans `.env`, puis relance
  `make dev` ; vide, c'est le modèle par défaut du fournisseur ;
- le quota journalier ne se reconstitue qu'au fil des heures ;
- **côté embeddings, ajoute une carte sur Voyage** (voir « Voyage AI ») ou passe à
  `EMBEDDING_PROVIDER=gemini` : sans l'un ni l'autre, 3 recherches neuves par minute au plus.

### La base vectorielle

Chaque passage y porte un vecteur par modèle d'embedding (`dense-voyage-voyage-4-lite`,
`dense-gemini-gemini-embedding-2`) et un vecteur lexical. Une question est vectorisée par le
modèle choisi et comparée aux vecteurs du même modèle ; si la base ne les contient pas,
l'assistant refuse et demande `make reindex`.

`make reindex` relit les pièces et reprend les vecteurs existants tant que le texte des passages
n'a pas changé ; il ne calcule que ce qui manque pour le fournisseur choisi. Si tu changes le
découpage, les vecteurs de l'autre fournisseur sont abandonnés (le script le dit) : recalcule-les
avec `make reindex REINDEX_ARGS="--embeddings voyage,gemini"`, les deux clés en main.

Pour changer une variable le temps d'une commande, mets-la **après** `make`
(`make eval LLM_PROVIDER=stub`) : écrite avant (`LLM_PROVIDER=stub make …`), elle est écrasée par
le `.env`.

### Gemini comme LLM

`LLM_PROVIDER=gemini` reste possible avec une clé Gemini, mais son palier gratuit est trop étroit
pour l'éval complète (une vingtaine de requêtes par jour sur les modèles « flash »).

Les clés restent dans `.env`, qui est ignoré par git. Ne les commite jamais : `make secrets` le
vérifie (motifs de clés Google, Groq, Voyage, Anthropic, OpenAI, et valeurs exactes de ton `.env`).

## Commandes

| Commande | Rôle |
|---|---|
| `make dev` | Lance tout (Ctrl-C arrête les trois services) |
| `make check` | Vérifie l'installation : bases, données, snapshot, santé des services, build du front, absence de clé dans git |
| `make test` | Tests unitaires des trois services et de l'éval |
| `make eval` | Évalue l'assistant sur `eval/preparation.yaml` (mode du `.env`) ; `SET=<fichier.yaml>` pour un autre jeu de questions au même format, `EVAL_MODEL=<modèle>` pour un autre LLM |
| `make eval-rapide` | Cinq questions seulement, pour itérer sans vider le quota |
| `make eval-stub` | La même évaluation, sans clé |
| `make reindex` | Revectorise ce qui a changé dans le corpus et réécrit le snapshot |
| `make db-reset` | Repart d'une base vide |
| `make corpus` | Régénère les PDF et le seed depuis `corpus/build/` |

## Comment ça marche

```
frontend ──HTTP──▶ backend ──HTTP──▶ ai-backend ──▶ Qdrant (passages vectorisés)
   (React)              (Express, Postgres)     (FastAPI)       ├──▶ Voyage (embeddings des questions)
                                                                └──▶ Groq (LLM, ou stub)
```

- **db/** : le schéma (migrations au format Supabase) et le seed : études, utilisateurs,
  dossiers, pièces, et des données structurées tirées des pièces (créances, baux, prêts).
- **backend/** : l'API de la plateforme. Chaque requête est cloisonnée à l'étude de
  l'utilisateur. Le contrat est dans [backend/API.md](backend/API.md).
- **ai-backend/** : l'assistant.
  - `app/chat` : la réponse à une question ;
  - `app/retrieval` : découpage, indexation et recherche dans Qdrant ;
  - `app/llm` : le LLM (Groq, Gemini ou le stub), derrière une interface commune
    (`app/llm/base.py`) ;
  - `app/embeddings` : les embeddings (Voyage ou Gemini, `app/embeddings/base.py`), et le cache
    disque des questions ;
  - `app/tools` : un registre d'outils (vide) et l'accès aux données structurées (fiche du
    dossier, créances, page d'une pièce).
- **corpus/** : les PDF, le snapshot Qdrant, le manifeste des pièces et le générateur.
- **eval/** : les questions et le runner.

### Le flux d'une question

Le front crée une conversation (`PUT /api/v1/chats`), envoie la question
(`POST /api/v1/chats/:id/messages`), puis interroge `GET /api/v1/chats/:id/messages` jusqu'à ce que
la réponse arrive. Il n'y a pas de streaming. Le back appelle l'IA (`POST /v1/assistant/reply`), qui
cherche les 8 passages les plus proches dans le dossier courant, les donne au LLM et renvoie la
réponse, un indice de confiance et les sources. Le back attend l'IA jusqu'à `AI_TIMEOUT_MS`
(240 s) ; l'IA s'arrête d'elle-même avant (200 s, attentes des quotas comprises).

### Les limites connues de l'assistant

- Une seule recherche, 8 passages au plus, toujours filtrée sur le dossier courant.
- Indisponible hors d'un dossier, et sans contexte sur le dossier.
- Un « indice de confiance » qui n'est que la moyenne des scores de similarité, affiché même quand
  l'assistant ne sait pas.
- Toutes les pièces retrouvées sont affichées comme sources, pertinentes ou non.
- Les pages scannées (images) ne sont pas lues.
- Pas d'aperçu des pièces, pas d'historique des conversations.

## Fournisseurs et modèles

L'architecture de l'assistant, ses fournisseurs et ses modèles peuvent changer. L'objectif : un
assistant qui fonctionne bien quel que soit le LLM ou le modèle d'embedding choisi, une
conception indépendante du modèle.

Les interfaces actuelles sont dans `ai-backend/app/llm/base.py` et
`ai-backend/app/embeddings/base.py` ; leur docstring dit comment ajouter un fournisseur.

## L'évaluation

`make eval` démarre un back et une IA à lui, avec le code et le `.env` du moment (sur
`EVAL_BACKEND_PORT` et `EVAL_AI_BACKEND_PORT`, à côté de `make dev` s'il tourne), pose chaque
question de
[eval/preparation.yaml](eval/preparation.yaml) par l'API, comme le ferait le front, et note :

- **justesse** : contrôle exact des éléments attendus (chiffres, noms), ou juge LLM (même
  fournisseur que l'assistant ; `JUDGE_MODEL` pour en changer) avec
  `make eval EVAL_ARGS="--juge llm"`. Le juge double les appels au LLM : garde-le pour quelques
  questions ;
- **sources** : précision (pas de pièce sans rapport) et rappel (les pièces attendues sont citées) ;
- **abstention** : « je ne trouve pas » quand la réponse n'est pas dans les pièces, sans indice de
  confiance ;
- **cloisonnement** : rien d'une autre étude.

Une question posée hors dossier compte 0 tant que la plateforme la refuse. Les résultats sont
écrits dans `eval/resultats/` (ignoré par git), avec le modèle du LLM et celui des embeddings.

```bash
make eval EVAL_ARGS="--ids B6,B7"          # quelques questions
make eval-rapide                            # cinq questions (champ « rapide » du fichier)
make eval SET=chemin/vers/questions.yaml    # un autre jeu de questions, au même format
make eval EVAL_MODEL=openai/gpt-oss-20b     # un autre modèle, le temps de l'éval
```

Le contrôle exact tolère les formulations équivalentes (« 186 000,00 € » ou « 186.000 € »
pour « 186 000 », « 10 octobre 2022 » pour « 10/10/2022 », « et » pour « & »).

**Une passe ne suffit pas toujours.** La température du LLM est à 0, mais Groq ne garantit pas
des réponses identiques d'un appel à l'autre : sur une même question, le modèle peut un jour
dresser le tableau et le lendemain s'abstenir (constaté sur A3 : 0 ou 0,56 avec le même code).
Avant de conclure sur un écart de quelques centièmes, rejoue les questions qui ont bougé
(`--ids`).

## Plusieurs clones sur le même poste

Les conteneurs et volumes Docker portent le nom `COMPOSE_PROJECT_NAME` (`apc` par
défaut). Pour un second clone, change dans son `.env` ce nom et les ports (`POSTGRES_PORT`,
`QDRANT_PORT`, `BACKEND_PORT`, `AI_BACKEND_PORT`, `FRONTEND_PORT`, `EVAL_BACKEND_PORT`,
`EVAL_AI_BACKEND_PORT`) : les adresses en sont tirées. Sans cela, les deux clones partagent les
mêmes bases, et `make db-reset` dans l'un vide l'autre.

`make dev` et `make eval` arrêtent d'abord un ancien service de ce dépôt resté sur leurs ports
(un `make dev` interrompu autrement que par Ctrl-C), et refusent de démarrer si un autre
programme les occupe.

## Conventions

Chaque dossier a un `CLAUDE.md` court : comment lancer, comment tester, les règles. En résumé :
TypeScript strict et ESLint, zod aux frontières de l'API, pydantic pour les schémas Python, tests à côté du
code.
