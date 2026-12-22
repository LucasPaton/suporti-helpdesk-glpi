#!/usr/bin/env bash
# Liga a API REST do GLPI e libera o acesso vindo de fora do container.
# Tambem define as colunas padrao da lista de chamados.
# A API vem desligada e o cliente padrao so aceita 127.0.0.1 (de dentro do container).
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose exec -T db sh -c 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" "$MARIADB_DATABASE"' <<'SQL'
INSERT INTO glpi_configs (context, name, value) VALUES ('core', 'enable_api', '1')
  ON DUPLICATE KEY UPDATE value = '1';
INSERT INTO glpi_configs (context, name, value) VALUES ('core', 'enable_api_login_credentials', '1')
  ON DUPLICATE KEY UPDATE value = '1';
UPDATE glpi_apiclients SET is_active = 1, ipv4_range_start = NULL, ipv4_range_end = NULL WHERE id = 1;
-- Colunas padrao da lista de chamados (a API nao permite mudar preferencias de exibicao):
-- status, requerente, tipo, prioridade, categoria, grupo atribuido e tempo para resolver.
DELETE FROM glpi_displaypreferences WHERE itemtype = 'Ticket' AND users_id = 0;
INSERT INTO glpi_displaypreferences (itemtype, num, `rank`, users_id) VALUES
  ('Ticket', 12, 1, 0), ('Ticket', 4, 2, 0), ('Ticket', 14, 3, 0), ('Ticket', 3, 4, 0),
  ('Ticket', 7, 5, 0), ('Ticket', 8, 6, 0), ('Ticket', 18, 7, 0);
SQL
echo "API REST habilitada."
