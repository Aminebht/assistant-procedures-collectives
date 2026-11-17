# CLAUDE.md — Assistant procédures collectives

Plateforme simplifiée des administrateurs et mandataires judiciaires, avec un
assistant documentaire. Tout est en français : l'interface, les pièces, les messages.

- Lancer : `make dev`. Vérifier : `make check`. Tester : `make test`. Mesurer : `make eval`
  (`make eval-rapide` pour cinq questions, `SET=<fichier.yaml>` pour un autre jeu).
- Chaque service a son `CLAUDE.md` : `frontend/`, `backend/`, `ai-backend/`,
  `db/`, `corpus/`, `eval/`.
- Cloisonnement : toute lecture de données filtre sur l'étude de l'utilisateur (Postgres et Qdrant).
- Fournisseurs : LLM Groq (`LLM_PROVIDER=groq|gemini|stub`), embeddings Voyage
  (`EMBEDDING_PROVIDER=voyage|gemini`, questions mises en cache dans `.cache/`). Sans clé :
  `LLM_PROVIDER=stub`. Quotas : README.
- Aucune clé dans git : `GROQ_API_KEY`, `VOYAGE_API_KEY` (et `GEMINI_API_KEY`) vivent dans `.env`
  (ignoré). `make secrets` le vérifie. Ne jamais afficher une clé dans un journal ou une sortie.
