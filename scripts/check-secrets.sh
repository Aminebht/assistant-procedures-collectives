#!/usr/bin/env bash
# Échoue si une clé d'API apparaît dans les fichiers suivis, dans l'index, dans l'historique git
# ou dans le snapshot Qdrant, ou si .env est suivi. Deux contrôles :
# - des motifs de clés connus : Google (AIza), Groq (gsk_), Voyage (pa-), Anthropic (sk-ant-),
#   OpenAI (sk-proj-) ;
# - les valeurs exactes des clés du .env local (*_API_KEY), sans jamais les afficher.
set -euo pipefail
cd "$(dirname "$0")/.."

pattern='AIza[0-9A-Za-z_-]{30,}|gsk_[0-9A-Za-z]{30,}|(^|[^0-9A-Za-z_-])pa-[0-9A-Za-z_-]{30,}|sk-(ant|proj)-[0-9A-Za-z_-]{20,}'
status=0
has_history() { git rev-parse --verify HEAD >/dev/null 2>&1; }

if git ls-files --error-unmatch .env >/dev/null 2>&1; then
  echo "ERREUR : .env est suivi par git" >&2
  status=1
fi
if git grep -nIE "$pattern" -- . ':!.env' >/dev/null 2>&1; then
  echo "ERREUR : clé trouvée dans un fichier suivi :" >&2
  git grep -lIE "$pattern" -- . >&2
  status=1
fi
if git diff --cached | grep -E "$pattern" >/dev/null; then
  echo "ERREUR : clé trouvée dans les modifications indexées" >&2
  status=1
fi
if has_history && git log -p --all | grep -E "$pattern" >/dev/null; then
  echo "ERREUR : clé trouvée dans l'historique git" >&2
  status=1
fi
# Le snapshot est binaire : on le parcourt aussi, une clé ne doit jamais y être.
snapshot=corpus/qdrant/pieces.snapshot
if [[ -f $snapshot ]] && LC_ALL=C grep -aqE "$pattern" "$snapshot"; then
  echo "ERREUR : clé trouvée dans le snapshot Qdrant" >&2
  status=1
fi

# Valeurs exactes des clés locales : partout sauf dans .env lui-même.
if [[ -f .env ]]; then
  while IFS='=' read -r name value; do
    # Une valeur écrite entre guillemets ou suivie d'un retour chariot se cherche sans eux.
    value="${value%$'\r'}"
    value="${value#[\"\']}"
    value="${value%[\"\']}"
    [[ -z "$value" ]] && continue
    where=()
    git grep -qIF -e "$value" -- . ':!.env' 2>/dev/null && where+=("fichiers suivis")
    git diff --cached | grep -F -e "$value" >/dev/null && where+=("index")
    has_history && git log -p --all | grep -F -e "$value" >/dev/null && where+=("historique")
    [[ -f $snapshot ]] && LC_ALL=C grep -aqF -e "$value" "$snapshot" && where+=("snapshot")
    [[ -d eval/resultats ]] && grep -rqF -e "$value" eval/resultats && where+=("eval/resultats (journaux locaux)")
    if [[ ${#where[@]} -gt 0 ]]; then
      echo "ERREUR : la valeur de $name apparaît dans : ${where[*]}" >&2
      status=1
    fi
  done < <(grep -E '^[A-Z_]+_API_KEY=' .env)
fi

[[ $status -eq 0 ]] && echo "secrets : aucune clé trouvée"
exit $status
