# eval — mesurer l'assistant

- Lancer : `make eval` (ou `make eval-stub`) depuis la racine. Quelques questions :
  `make eval EVAL_ARGS="--ids A1,B9"`.
- Rappel de la recherche, sans LLM ni quota Groq : `make rappel [SET=…]
  RAPPEL_ARGS="--reponses eval/resultats/<éval>.json"` (`rappel.py`). Il dit, pour chaque
  élément attendu, s'il est dans les passages envoyés au LLM, et sinon où il est dans l'index.
  Il tourne dans l'environnement du ai-backend, dont il importe la recherche.
- Second LLM vérificateur : `make verificateur [RESULTATS=…]` (`verificateur.py`) le fait juger
  les réponses justes d'une éval, puis les mêmes avec une erreur glissée (montant changé,
  nombres échangés) : fausses alertes et erreurs repérées. Sans Groq.
- Tests : `uv run pytest`, lint : `uv run ruff check .`.
- `preparation.yaml` : les questions et leurs attentes ; le format est décrit en tête du fichier.
  Une réponse attendue se vérifie contre le texte des pièces avant d'être écrite.
- Le runner passe par l'API du backend, comme le front : il mesure la plateforme entière.
- Juge LLM (`--juge llm`) : même fournisseur que l'assistant (Groq ou Gemini), modèle
  `JUDGE_MODEL`. Il double les appels : le réserver à quelques questions (`--ids`).
