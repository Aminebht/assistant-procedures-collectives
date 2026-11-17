#!/usr/bin/env bash
# Vérifie l'installation : clés présentes pour les fournisseurs choisis, bases démarrées, données
# en place, collection restaurée et vectorisée par le bon modèle, et santé du backend, du
# ai-backend (démarrés le temps du contrôle) et du build du front.
set -euo pipefail
cd "$(dirname "$0")/.."

ok() { printf '  ✓ %s\n' "$1"; }
fail() { printf '  ✗ %s\n' "$1" >&2; exit 1; }

psql() { docker compose exec -T postgres psql -tA -U apc -d apc -c "$1"; }

# Vérifie qu'une clé est renseignée et a la forme attendue, sans jamais l'afficher.
key() {
  local name=$1 prefix=$2 value=${!1:-}
  [[ -n "$value" ]] || fail "$name est vide : suis « Clés et quotas » dans le README, ou passe LLM_PROVIDER=stub"
  [[ "$value" == "$prefix"* ]] || fail "$name ne commence pas par $prefix : vérifie le copier-coller"
  ok "$name renseignée"
}

provider="${LLM_PROVIDER:-groq}"
echo "Clés (LLM_PROVIDER=$provider)"
case "$provider" in
  groq) key GROQ_API_KEY gsk_ ;;
  gemini) key GEMINI_API_KEY AIza ;;
  stub) ok "mode stub : aucune clé, recherche lexicale" ;;
  *) fail "LLM_PROVIDER inconnu : $provider (groq, gemini ou stub)" ;;
esac
expected_vector=""
if [[ "$provider" != stub ]]; then
  case "${EMBEDDING_PROVIDER:-voyage}" in
    voyage) key VOYAGE_API_KEY pa- ; model="${EMBEDDING_MODEL:-voyage-4-lite}" ;;
    gemini) key GEMINI_API_KEY AIza ; model="${EMBEDDING_MODEL:-gemini-embedding-2}" ;;
    *) fail "EMBEDDING_PROVIDER inconnu : ${EMBEDDING_PROVIDER} (voyage ou gemini)" ;;
  esac
  expected_vector="dense-$(printf '%s-%s' "${EMBEDDING_PROVIDER:-voyage}" "$model" | tr 'A-Z' 'a-z' | sed -E 's/[^a-z0-9.-]+/-/g')"
fi

echo "Bases"
[[ "$(psql 'select count(*) from dossiers')" == 3 ]] && ok "postgres : 3 dossiers" || fail "postgres : dossiers absents"
docs="$(psql 'select count(*) from documents')"
[[ "$docs" -ge 40 ]] && ok "postgres : $docs pièces" || fail "postgres : $docs pièces seulement"

points="$(curl -fsS "${QDRANT_URL:-http://localhost:16333}/collections/pieces" | sed -E 's/.*"points_count":([0-9]+).*/\1/' || true)"
[[ "$points" =~ ^[0-9]+$ && "$points" -gt 0 ]] && ok "qdrant : $points passages" || fail "qdrant : collection vide"
if [[ -n "$expected_vector" ]]; then
  curl -fsS "${QDRANT_URL:-http://localhost:16333}/collections/pieces" | grep "\"$expected_vector\"" >/dev/null \
    && ok "qdrant : vecteurs « $expected_vector »" \
    || fail "qdrant : pas de vecteur « $expected_vector » (modèle d'embedding changé ? make reindex)"
fi

missing=0
while IFS= read -r chemin; do [[ -f "corpus/pdf/$chemin" ]] || missing=$((missing + 1)); done < <(psql 'select chemin from documents')
[[ $missing -eq 0 ]] && ok "corpus : tous les PDF sont présents" || fail "corpus : $missing PDF manquants"

echo "Services"
scripts/with-services.sh bash -c '
  set -e
  curl -fsS "http://localhost:${AI_BACKEND_PORT:-8100}/health" >/dev/null && echo "  ✓ ai-backend répond"
  curl -fsS "http://localhost:${BACKEND_PORT:-4000}/health" >/dev/null && echo "  ✓ backend répond"
  token=$(curl -fsS -H "content-type: application/json" \
    -d "{\"email\":\"aj.martin@etude-a.test\",\"password\":\"motdepasse-a\"}" \
    "http://localhost:${BACKEND_PORT:-4000}/api/v1/auth/login" | sed -E "s/.*\"token\":\"([^\"]+)\".*/\1/")
  n=$(curl -fsS -H "authorization: Bearer $token" "http://localhost:${BACKEND_PORT:-4000}/api/v1/projects" | grep -o "\"id\"" | wc -l | tr -d " ")
  [[ "$n" == 2 ]] && echo "  ✓ connexion étude A : 2 dossiers visibles" || { echo "  ✗ étude A voit $n dossiers" >&2; exit 1; }
'
(cd frontend && npm run build >/dev/null 2>&1) && ok "frontend : build" || fail "frontend : le build échoue"
echo "Tout est en place."
