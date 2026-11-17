# eval — mesurer l'assistant

- Lancer : `make eval` (ou `make eval-stub`) depuis la racine. Quelques questions :
  `make eval EVAL_ARGS="--ids A1,B9"`.
- Tests : `uv run pytest`, lint : `uv run ruff check .`.
- `preparation.yaml` : les questions et leurs attentes ; le format est décrit en tête du fichier.
  Une réponse attendue se vérifie contre le texte des pièces avant d'être écrite.
- Le runner passe par l'API du backend, comme le front : il mesure la plateforme entière.
- Juge LLM (`--juge llm`) : même fournisseur que l'assistant (Groq ou Gemini), modèle
  `JUDGE_MODEL`. Il double les appels : le réserver à quelques questions (`--ids`).
