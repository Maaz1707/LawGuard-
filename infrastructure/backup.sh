#!/usr/bin/env sh
set -eu
: "${POSTGRES_PASSWORD:?POSTGRES_PASSWORD is required}"
backup_directory=${1:-./backups}
mkdir -p "$backup_directory"
timestamp=$(date -u +%Y%m%dT%H%M%SZ)
docker compose exec -T postgres pg_dump -U lawguard -d lawguard --format=custom > "$backup_directory/lawguard-$timestamp.dump"
echo "$backup_directory/lawguard-$timestamp.dump"
