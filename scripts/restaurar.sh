#!/usr/bin/env bash
# Restaura um backup: ./scripts/restaurar.sh backups/glpi-AAAAMMDD-HHMMSS.sql.gz
# ATENCAO: substitui o conteudo atual do banco.
set -euo pipefail
cd "$(dirname "$0")/.."
[ $# -eq 1 ] && [ -f "$1" ] || { echo "uso: $0 arquivo.sql.gz" >&2; exit 1; }
gunzip -c "$1" | docker compose exec -T db sh -c 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" "$MARIADB_DATABASE"'
echo "Backup restaurado de $1"
