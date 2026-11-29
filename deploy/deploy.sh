#!/usr/bin/env bash
# Buduje i uruchamia instalację (na serwerze, w katalogu projektu).
#   deploy/deploy.sh             → produkcja (.env)
#   deploy/deploy.sh demo        → demo (.env.demo, projekt compose zespol-demo)
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "${1:-}" = demo ]; then plik=.env.demo; projekt=(-p zespol-demo --env-file .env.demo); else plik=.env; projekt=(); fi
[ -f "$plik" ] || { echo "Brak $plik — skopiuj .env.example i uzupełnij."; exit 1; }
if grep -q 'replace-with' "$plik"; then echo "W $plik zostały wartości z szablonu:"; grep -n 'replace-with' "$plik"; exit 1; fi
tunel=$(grep -E '^TUNEL_DIR=' "$plik" | cut -d= -f2-); tunel=${tunel:-./deploy/cloudflared}
profil=(); [ -f "$tunel/config.yml" ] && profil=(--profile tunnel)
docker compose "${projekt[@]}" "${profil[@]}" build
docker compose "${projekt[@]}" "${profil[@]}" up -d
for _ in $(seq 1 40); do [ "$(docker compose "${projekt[@]}" ps web --format '{{.Health}}')" = healthy ] && break; sleep 3; done
[ "$(docker compose "${projekt[@]}" ps web --format '{{.Health}}')" = healthy ] || { docker compose "${projekt[@]}" logs --tail 60 web; exit 1; }
[ "${1:-}" = demo ] && docker compose "${projekt[@]}" exec -T web python manage.py odswiez_demo
docker compose "${projekt[@]}" ps
echo "Gotowe. Konto serwisowe: docker compose ${projekt[*]} exec web python manage.py createsuperuser (panel serwisowy: /serwis/)"
