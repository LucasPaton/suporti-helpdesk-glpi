#!/usr/bin/env bash
# Backup manual do banco do GLPI em backups/glpi-AAAAMMDD-HHMMSS.sql.gz
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p backups
arquivo="backups/glpi-$(date +%Y%m%d-%H%M%S).sql.gz"
docker compose exec -T db sh -c 'mariadb-dump -uroot -p"$MARIADB_ROOT_PASSWORD" --single-transaction "$MARIADB_DATABASE"' | gzip > "$arquivo"
echo "Backup salvo em $arquivo"
