#!/bin/bash
set -e

# Eksportuj zmienne env żeby cron mógł je odczytać (chmod 600 — zawiera sekrety)
printenv | grep -v "^_" > /etc/environment
chmod 600 /etc/environment

crontab /app/cron/crontab
exec cron -f
