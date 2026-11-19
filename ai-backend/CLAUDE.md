# ai-backend — l'assistant (FastAPI)

- Lancer : `make dev` depuis la racine. Seul : `uv run uvicorn app.main:app --port 8100 --reload`,
  qui lit `../.env` mais pas `QDRANT_URL` ni `DATABASE_URL`, que le Makefile tire des ports.
- Tests : `uv run pytest`, lint : `uv run ruff check app && uv run ruff format --check app`.
- Réindexer le corpus : `make reindex [REINDEX_ARGS="--embeddings voyage,gemini"]` (reprend les
  vecteurs inchangés de la collection, calcule ce qui manque ; voir le docstring de
  `app/retrieval/ingest.py`). Il restaure d'abord la collection : sans elle, rien n'est repris
  et le snapshot réécrit perd les vecteurs de l'autre fournisseur.
- Auditer le découpage avant de réindexer : `make audit [AUDIT_ARGS=--detail]`
  (`app/retrieval/audit.py`), sans vecteur ni base : lignes de tableau séparées de leur en-tête,
  phrases coupées, passages sans titre, filigrane, texte perdu, pages scannées.

Modules : `app/chat` (réponse ; `verificateur.py` : second LLM qui juge chaque affirmation,
`VERIFICATEUR=aucun|gemini|groq`), `app/retrieval` (découpage, index, recherche, snapshot),
`app/llm` (Groq, Gemini ou stub), `app/embeddings` (Voyage ou Gemini, cache disque des
questions), `app/ocr` (OCR des pages scannées à l'indexation, `OCR_PROVIDER=aucun|gemini`, cache
disque), `app/ratelimit.py`
(limites des paliers gratuits, attente sur 429), `app/tools` (registre d'outils, vide, et accès aux données).
Route appelée par le backend : `POST /v1/assistant/reply` (jeton interne).

Règles :
- pydantic pour tous les schémas d'entrée et de sortie.
- Toute recherche Qdrant passe par `scope_filter` : l'étude est toujours filtrée.
- Le même modèle d'embedding vectorise pièces et questions. Chaque passage porte un vecteur dense
  par modèle, nommé d'après lui (`dense-voyage-voyage-4-lite`, `dense-gemini-gemini-embedding-2`) ;
  `EMBEDDING_PROVIDER` choisit celui des questions. Un autre `EMBEDDING_MODEL` impose
  `make reindex`, qui reprend les vecteurs dont le texte n'a pas changé.
- Les appels HTTP (Groq, Voyage) passent par un `RateLimiter` et `post_with_retry` ; Gemini
  (SDK) par `with_retry`, avec un `RateLimiter` pour ses embeddings seulement. Une réponse
  tourne sous une échéance de 200 s (`run_within`) : aucune attente ne la dépasse ; un 429 qui
  la dépasserait lève `QuotaExhausted`, que la route rend en 429 et l'interface en « quota du
  fournisseur atteint » ; un 5xx rend l'erreur du fournisseur. Le back attend 240 s
  (`AI_TIMEOUT_MS`).
- Erreurs de la route : 401 (jeton interne), 422 (corps invalide, `dossier_id` vide compris),
  429 `code: quota`, 503 `code: configuration` (clé absente, `ConfigurationError`) ou
  `code: index` (base à réindexer). Journaux : une ligne par réponse, identifiants et mesures,
  jamais la question ni la réponse.
- Ajouter un fournisseur : le contrat et les étapes sont dans la docstring de `app/llm/base.py`
  et de `app/embeddings/base.py`.
- Les embeddings de questions passent par `CachedEmbedder` (`EMBEDDING_CACHE`, SQLite sous
  `.cache/`, clé = fournisseur, modèle, dimension, texte) ; les pièces, jamais.
- Tests à côté du code (`test_*.py`).
