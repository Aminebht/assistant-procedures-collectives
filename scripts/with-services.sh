#!/usr/bin/env bash
# Lance la commande donnée avec un backend et un ai-backend démarrés pour elle.
# Ils tournent sur leurs propres ports (EVAL_BACKEND_PORT, EVAL_AI_BACKEND_PORT), à côté de
# make dev s'il tourne, avec le code et l'environnement courants (LLM_PROVIDER, LLM_MODEL,
# EMBEDDING_PROVIDER compris) : l'éval mesure toujours le code tel qu'il est, jamais un service
# lancé plus tôt. Ils s'arrêtent avec la commande.
set -euo pipefail
cd "$(dirname "$0")/.."

export BACKEND_PORT="${EVAL_BACKEND_PORT:-4100}"
export AI_BACKEND_PORT="${EVAL_AI_BACKEND_PORT:-8200}"
export AI_BACKEND_URL="http://localhost:$AI_BACKEND_PORT"
LOGS=eval/resultats/logs
pids=()

healthy() { curl -fsS "$1" >/dev/null 2>&1; }

wait_for() {
  for _ in $(seq 1 60); do
    healthy "$1" && return 0
    sleep 1
  done
  echo "le service $1 ne répond pas (journaux dans $LOGS)" >&2
  return 1
}

# Chaque service dans son groupe de processus : on arrête aussi ses enfants (uv, npx).
set -m
cleanup() {
  for pid in "${pids[@]+"${pids[@]}"}"; do kill -- "-$pid" 2>/dev/null || true; done
  # Attendre la fin de l'arrêt : les ports sont libres quand la commande rend la main.
  wait 2>/dev/null || true
}
trap cleanup EXIT

scripts/liberer-ports.sh "$AI_BACKEND_PORT" "$BACKEND_PORT"
mkdir -p "$LOGS"
(cd ai-backend && exec uv run uvicorn app.main:app --port "$AI_BACKEND_PORT") >"$LOGS/ai-backend.log" 2>&1 &
pids+=($!)
(cd backend && exec npx tsx src/server.ts) >"$LOGS/backend.log" 2>&1 &
pids+=($!)
set +m
wait_for "http://localhost:$AI_BACKEND_PORT/health"
wait_for "http://localhost:$BACKEND_PORT/health"

"$@"
