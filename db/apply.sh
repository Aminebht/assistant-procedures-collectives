#!/usr/bin/env bash
# Applique les migrations puis le seed, dans le conteneur postgres.
#   db/apply.sh          applique seulement si la base est vide
#   db/apply.sh --reset  repart d'une base vide
set -euo pipefail
cd "$(dirname "$0")"

psql() { docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -q -U apc -d apc "$@"; }

if [[ "${1:-}" == "--reset" ]]; then
  psql -c "drop schema public cascade; create schema public;"
fi

if [[ "$(psql -tAc "select to_regclass('public.etudes') is not null")" == "t" ]]; then
  echo "base déjà initialisée (db/apply.sh --reset pour repartir de zéro)"
  exit 0
fi

for migration in migrations/*.sql; do
  echo "migration ${migration##*/}"
  psql < "$migration"
done
echo "seed"
psql < seed.sql
