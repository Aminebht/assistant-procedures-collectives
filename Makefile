# Commandes du projet. Lancer `make help` pour la liste.
SHELL := /bin/bash
-include .env
# Adresses tirées des ports : changer un port dans .env suffit (voir « Plusieurs clones »).
POSTGRES_PORT ?= 55432
QDRANT_PORT ?= 16333
BACKEND_PORT ?= 4000
AI_BACKEND_PORT ?= 8100
FRONTEND_PORT ?= 5173
DATABASE_URL ?= postgres://apc:apc@localhost:$(POSTGRES_PORT)/apc
QDRANT_URL ?= http://localhost:$(QDRANT_PORT)
AI_BACKEND_URL ?= http://localhost:$(AI_BACKEND_PORT)
# Questions de make eval, et modèle du LLM le temps d'une éval (vide : LLM_MODEL).
SET ?= eval/preparation.yaml
EVAL_MODEL ?=
export

AI := ai-backend
BACK := backend
FRONT := frontend

.PHONY: help install up down db db-reset restore dev check test eval eval-rapide eval-stub rappel verificateur audit reindex secrets corpus

help: ## Affiche cette aide
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  make %-12s %s\n", $$1, $$2}'

.env:
	cp .env.example .env

install: .env ## Installe les dépendances des trois services et de l'éval
	@node -e 'const [a, b] = process.versions.node.split(".").map(Number); process.exit(a > 22 || (a === 22 && b >= 9) ? 0 : 1)' \
	  || { echo "Node 22.9 ou plus récent est requis (node --version : $$(node --version))" >&2; exit 1; }
	cd $(BACK) && npm ci
	cd $(FRONT) && npm ci
	cd $(AI) && uv sync
	cd eval && uv sync

up: .env ## Démarre postgres et qdrant (Docker)
	docker compose up -d --wait

down: ## Arrête les conteneurs (les données sont gardées)
	docker compose down

db: up ## Applique migrations et seed si la base est vide
	db/apply.sh

db-reset: up ## Repart d'une base vide (migrations et seed)
	db/apply.sh --reset

restore: up ## Restaure la collection Qdrant depuis le snapshot si elle manque
	cd $(AI) && uv run python -m app.retrieval.snapshot restore

dev: db restore ## Lance tout : front, back, ai-backend (Ctrl-C arrête tout)
	@scripts/liberer-ports.sh $(AI_BACKEND_PORT) $(BACKEND_PORT) $(FRONTEND_PORT)
	@echo "Front : http://localhost:$(FRONTEND_PORT)  (Ctrl-C pour tout arrêter)"
	@trap 'kill 0' INT TERM; \
	  (cd $(AI) && uv run uvicorn app.main:app --port $(AI_BACKEND_PORT) --reload) & \
	  (cd $(BACK) && npm run dev) & \
	  (cd $(FRONT) && npm run dev) & \
	  wait

check: db restore secrets ## Vérifie l'installation : clés, bases, données, snapshot, services, build du front
	scripts/check.sh

test: ## Tests unitaires des trois services et de l'éval
	cd $(BACK) && npm run typecheck && npm run lint && npm test
	cd $(FRONT) && npm run typecheck && npm run lint && npm test
	cd $(AI) && uv run ruff check app && uv run ruff format --check app && uv run pytest -q
	cd eval && uv run ruff check . && uv run pytest -q

eval: db restore ## Évalue l'assistant (SET=fichier.yaml, EVAL_MODEL=modèle, EVAL_ARGS="--ids A1,B9")
	LLM_MODEL="$(or $(EVAL_MODEL),$(LLM_MODEL))" scripts/with-services.sh \
	  uv run --project eval python eval/run_eval.py "$(SET)" $(EVAL_ARGS)

eval-rapide: ## Cinq questions seulement (un quart du quota d'une éval complète environ)
	$(MAKE) eval EVAL_ARGS="--rapide $(EVAL_ARGS)"

eval-stub: ## L'éval complète sans clé, en mode stub
	$(MAKE) eval LLM_PROVIDER=stub

rappel: db restore ## Rappel de la recherche, sans LLM (SET=fichier.yaml, RAPPEL_ARGS="--ids A1 --reponses <json>")
	cd $(AI) && PYTHONPATH=.:../eval uv run --with pyyaml==6.0.2 python ../eval/rappel.py "../$(SET)" $(RAPPEL_ARGS)

# Résultat d'éval que mesure make verificateur : le dernier du jeu principal par défaut.
RESULTATS ?= $(lastword $(sort $(wildcard eval/resultats/*-preparation-*.json)))

verificateur: db restore ## Mesure le second LLM vérificateur : réponses justes et erreurs glissées (RESULTATS=…, VERIF_ARGS="--ids A4")
	cd $(AI) && VERIFICATEUR=$(or $(filter-out aucun,$(VERIFICATEUR)),gemini) PYTHONPATH=.:../eval \
	  uv run --with pyyaml==6.0.2 python ../eval/verificateur.py "../$(RESULTATS)" $(VERIF_ARGS)

audit: ## Audit du découpage des pièces en passages, sans vecteur ni base (AUDIT_ARGS=--detail)
	cd $(AI) && uv run python -m app.retrieval.audit $(AUDIT_ARGS)

reindex: db restore ## Revectorise ce qui a changé et réécrit le snapshot (REINDEX_ARGS="--embeddings voyage,gemini")
	cd $(AI) && uv run python -m app.retrieval.ingest --snapshot $(REINDEX_ARGS)

corpus: ## Régénère les PDF, le seed et le manifeste (puis make db-reset et make reindex)
	cd corpus/build && uv run python generer.py

secrets: ## Cherche une clé d'API dans les fichiers suivis et l'historique git
	scripts/check-secrets.sh
