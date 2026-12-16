#!/usr/bin/env bash
# Liga a API REST do GLPI e libera o acesso vindo de fora do container.
# A API vem desligada e o cliente padrao so aceita 127.0.0.1 (de dentro do container).
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose exec -T db sh -c 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" "$MARIADB_DATABASE"' <<'SQL'
INSERT INTO glpi_configs (context, name, value) VALUES ('core', 'enable_api', '1')
  ON DUPLICATE KEY UPDATE value = '1';
INSERT INTO glpi_configs (context, name, value) VALUES ('core', 'enable_api_login_credentials', '1')
  ON DUPLICATE KEY UPDATE value = '1';
UPDATE glpi_apiclients SET is_active = 1, ipv4_range_start = NULL, ipv4_range_end = NULL WHERE id = 1;
SQL
echo "API REST habilitada."
