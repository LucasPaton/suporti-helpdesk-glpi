# Versao PowerShell de habilitar_api.sh (Windows, sem Git Bash).
# Liga a API REST do GLPI, libera o acesso de fora do container e define as colunas da lista de chamados.
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

$sql = @'
INSERT INTO glpi_configs (context, name, value) VALUES ('core', 'enable_api', '1')
  ON DUPLICATE KEY UPDATE value = '1';
INSERT INTO glpi_configs (context, name, value) VALUES ('core', 'enable_api_login_credentials', '1')
  ON DUPLICATE KEY UPDATE value = '1';
UPDATE glpi_apiclients SET is_active = 1, ipv4_range_start = NULL, ipv4_range_end = NULL WHERE id = 1;
DELETE FROM glpi_displaypreferences WHERE itemtype = 'Ticket' AND users_id = 0;
INSERT INTO glpi_displaypreferences (itemtype, num, `rank`, users_id) VALUES
  ('Ticket', 12, 1, 0), ('Ticket', 4, 2, 0), ('Ticket', 14, 3, 0), ('Ticket', 3, 4, 0),
  ('Ticket', 7, 5, 0), ('Ticket', 8, 6, 0), ('Ticket', 18, 7, 0);
'@

$sql | docker compose exec -T db sh -c 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" "$MARIADB_DATABASE"'
if ($LASTEXITCODE -ne 0) { throw "falha ao habilitar a API (codigo $LASTEXITCODE)" }
Write-Host "API REST habilitada."
