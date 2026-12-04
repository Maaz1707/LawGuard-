#!/usr/bin/env sh
set -eu
dump_file=${1:?usage: infrastructure/restore.sh BACKUP.dump}
test -f "$dump_file"
docker compose exec -T postgres pg_restore -U lawguard -d lawguard --clean --if-exists < "$dump_file"
