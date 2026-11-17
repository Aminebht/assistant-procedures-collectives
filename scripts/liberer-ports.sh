#!/usr/bin/env bash
# Libère les ports donnés avant de lancer les services de ce dépôt.
# Un backend, un ai-backend ou un frontend (vite) resté en vie (make dev arrêté
# par un kill, éval interrompue) est arrêté : il tournerait avec l'ancien code ou l'ancien .env.
# Tout autre programme sur le port est laissé en place, et le script échoue en le nommant.
set -euo pipefail
# Chemin physique : lsof donne le dossier courant des processus sans lien symbolique.
racine="$(cd "$(dirname "$0")/.." && pwd -P)"

for port in "$@"; do
  pids="$(lsof -nP -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)"
  for pid in $pids; do
    commande="$(ps -o command= -p "$pid" 2>/dev/null || true)"
    dossier="$(lsof -a -p "$pid" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p' || true)"
    if [[ "$commande" =~ (uvicorn|tsx|server\.ts|app\.main|vite) && "$dossier" == "$racine"/* ]]; then
      echo "port $port : arrêt d'un ancien service de ce dépôt (pid $pid)" >&2
      kill "$pid" 2>/dev/null || true
    else
      echo "port $port occupé par un autre programme (pid $pid : ${commande:0:80})." >&2
      echo "Arrête-le, ou change le port dans .env (voir « Plusieurs clones » dans le README)." >&2
      exit 1
    fi
  done
  for _ in $(seq 1 20); do
    lsof -nP -tiTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1 || continue 2
    sleep 0.25
  done
  echo "port $port : l'ancien service ne s'arrête pas, arrête-le à la main (kill -9)" >&2
  exit 1
done
