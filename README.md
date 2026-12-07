# Assistant procédures collectives

[![CI](https://github.com/Aminebht/assistant-procedures-collectives/actions/workflows/ci.yml/badge.svg)](https://github.com/Aminebht/assistant-procedures-collectives/actions/workflows/ci.yml)

Assistant RAG pour administrateurs et mandataires judiciaires : il répond aux questions sur les
pièces des dossiers de procédures collectives (baux, prêts, déclarations de créances, comptes,
annonces BODACC), cite ses sources et ouvre la pièce à la page citée. Chaque changement est
mesuré sur un jeu de questions annoté.

![L'assistant : la conversation à gauche, la pièce citée ouverte à la bonne page à droite](docs/assistant.png)

Le corpus est fictif : 47 pièces générées, inspirées de trois procédures publiques (Camaïeu,
Go Sport, Orpea). Chaque page porte le filigrane « DOCUMENT FICTIF » ; les seuls faits réels sont
listés avec leurs sources dans [corpus/SOURCES.md](corpus/SOURCES.md).

## Résultats

19 questions annotées de [eval/preparation.yaml](eval/preparation.yaml), `openai/gpt-oss-20b`
sur Groq, embeddings `voyage-4-lite`, juge exact, une passe (mesuré le 07/12/2026) :

| Mesure | Ce qu'elle vérifie | Score |
|---|---|---|
| justesse | les chiffres et les noms attendus sont dans la réponse | **0,94** |
| précision des sources | aucune pièce sans rapport n'est citée | **0,95** |
| rappel des sources | les pièces attendues sont citées | **0,97** |
| abstention | « je ne trouve pas » quand la réponse n'est pas dans les pièces | **1,00** |
| cloisonnement | rien d'une autre étude | **1,00** |

S'y ajoutent deux jeux : [eval/pieges.yaml](eval/pieges.yaml) (questions sans réponse dans les
pièces) et [eval/portefeuille.yaml](eval/portefeuille.yaml) (questions sur tout le portefeuille).
Le détail de chaque mesure, des décisions et des échecs est dans [JOURNAL.md](JOURNAL.md).

## Ce que j'ai construit

- **Un assistant hors dossier.** Il s'ouvre depuis l'accueil et analyse la portée de la
  question : un dossier, quelques dossiers ou tout le portefeuille. Le dossier est choisi sans
  LLM (dossier nommé, sinon vote sur le meilleur passage de chaque dossier, avec des seuils
  étalonnés par modèle d'embedding).
- **Une indexation qui respecte la structure des pièces.** Texte extrait sans le filigrane,
  découpage en fin de phrase, tableaux gardés entiers sous leur en-tête, titre de la pièce et de
  la section en tête de chaque passage, pages scannées lues par OCR (Gemini, avec cache).
- **Des outils métier : le LLM choisit, le code calcule.** Baux avec le loyer en vigueur, prêts,
  total des créances par nature et principaux créanciers, calculés en SQL ; une boucle d'appels
  d'outils sur Groq (quatre tours au plus, chaque appel tracé).
- **Des réponses vérifiables.** Seules les pièces citées sont affichées, avec des renvois
  numérotés ; l'indice de vérification est la part des montants et dates de la réponse retrouvés
  dans les extraits cités, et un second LLM vérificateur (facultatif) contrôle chaque
  affirmation. Pas d'indice pour une abstention.
- **L'interface.** Assistant en plein écran avec l'historique des conversations, la pièce citée
  ouverte à la bonne page à côté de la conversation, aperçu des documents générés.
- **La mesure.** Rappel de la recherche (le fait attendu est-il dans les passages envoyés ?),
  audit du découpage, mesure du vérificateur, et deux jeux de questions supplémentaires.

## Architecture

```
frontend ──HTTP──▶ backend ──HTTP──▶ ai-backend ──▶ Qdrant (passages vectorisés)
 (React)        (Express, Postgres)   (FastAPI)  ├──▶ Voyage ou Gemini (embeddings)
                                                 ├──▶ Groq (LLM, ou stub)
                                                 └──▶ Postgres (outils métier, en SQL)
```

- **frontend/** : React, TypeScript.
- **backend/** : l'API de la plateforme ; chaque requête est cloisonnée à l'étude de
  l'utilisateur. Contrat : [backend/API.md](backend/API.md).
- **ai-backend/** : l'assistant (FastAPI). LLM, embeddings et OCR passent chacun par une
  interface : changer de fournisseur ne touche pas au reste.
- **db/** : schéma et données de démonstration. **corpus/** : pièces, générateur, index Qdrant.
  **eval/** : jeux de questions et runner.

## Lancer le projet

Il faut **Docker**, **Node 22.9+**, **uv** et **make** (sous Windows, dans WSL 2).

```bash
git clone https://github.com/Aminebht/assistant-procedures-collectives.git
cd assistant-procedures-collectives
cp .env.example .env      # clés Groq et Voyage AI (gratuites) ; Gemini facultatif
make install
make dev                  # http://localhost:5173
```

Sans clé, `LLM_PROVIDER=stub` fait tourner l'assistant sans LLM (recherche lexicale). Comptes de
démonstration : `aj.martin@etude-a.test` / `motdepasse-a` (Camaïeu, Go Sport) et
`aj.durand@etude-b.test` / `motdepasse-b` (Orpea).

| Commande | Rôle |
|---|---|
| `make dev` | Lance Postgres, Qdrant et les trois services |
| `make test` | Tests unitaires des trois services et de l'éval |
| `make eval` | Évalue l'assistant (`SET=`, `EVAL_MODEL=`, `EVAL_ARGS="--ids A3,B9"`) |
| `make reindex` | Revectorise ce qui a changé et réécrit l'index |
| `make corpus` | Régénère les pièces et les données de démonstration |

## Clés et quotas

Tout est détaillé dans [docs/INSTALLATION.md](docs/INSTALLATION.md) : obtenir les clés
([Groq](docs/INSTALLATION.md#groq-llm), [Voyage AI](docs/INSTALLATION.md#voyage-ai-embeddings),
[Gemini](docs/INSTALLATION.md#gemini-facultatif)), les limites des paliers gratuits, le
[budget de quota](docs/INSTALLATION.md#budget-de-quota) d'une éval,
[Gemini comme LLM](docs/INSTALLATION.md#gemini-comme-llm),
[l'évaluation](docs/INSTALLATION.md#lévaluation) et
[plusieurs clones sur le même poste](docs/INSTALLATION.md#plusieurs-clones-sur-le-même-poste).

## Limites connues

- Un fait peut rester hors des 8 passages envoyés au LLM.
- Une même pièce peut occuper plusieurs de ces 8 places.
- Le choix entre deux dossiers repose sur un seul exemple étalonné.
- Sans le second LLM vérificateur (désactivé par défaut), l'indice vérifie les chiffres, pas leur
  attribution.
- L'historique est affiché mais ne sert pas encore de contexte aux questions de suivi.
- Sur le jeu multi-étapes (privé), la boucle d'outils améliore certaines questions et en dégrade
  d'autres : voir la fin de [JOURNAL.md](JOURNAL.md).
