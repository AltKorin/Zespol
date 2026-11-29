#!/usr/bin/env bash
# Kopia bazy (cron hosta, np. 0 3 * * *): deploy/backups/zespol-RRRR-MM-DD.sql.gz, 14 ostatnich.
#   deploy/backup.sh [demo]   — demo zwykle nie potrzebuje kopii (reset co godzinę)
set -euo pipefail
cd "$(dirname "$0")/.."
projekt=(); [ "${1:-}" = demo ] && projekt=(-p zespol-demo --env-file .env.demo)
mkdir -p deploy/backups
plik="deploy/backups/zespol${1:+-$1}-$(date +%F).sql.gz"
docker compose "${projekt[@]}" exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' | gzip > "$plik"
[ -s "$plik" ] || { echo "Pusta kopia: $plik"; exit 1; }
ls -1t deploy/backups/zespol${1:+-$1}-*.sql.gz | tail -n +15 | xargs -r rm --
echo "$plik"
