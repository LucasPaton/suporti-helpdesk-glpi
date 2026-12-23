# Versao PowerShell de backup.sh: salva backups\glpi-AAAAMMDD-HHMMSS.sql.gz
# O dump e compactado dentro do container e copiado com "docker compose cp",
# porque o pipe do Windows PowerShell corrompe dados binarios.
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

New-Item -ItemType Directory -Force backups | Out-Null
$arquivo = "backups/glpi-$(Get-Date -Format yyyyMMdd-HHmmss).sql.gz"

docker compose exec -T db sh -c 'mariadb-dump -uroot -p"$MARIADB_ROOT_PASSWORD" --single-transaction "$MARIADB_DATABASE" | gzip > /tmp/backup.sql.gz'
if ($LASTEXITCODE -ne 0) { throw "falha no dump (codigo $LASTEXITCODE)" }
docker compose cp db:/tmp/backup.sql.gz $arquivo
if ($LASTEXITCODE -ne 0) { throw "falha ao copiar o backup (codigo $LASTEXITCODE)" }
docker compose exec -T db rm -f /tmp/backup.sql.gz | Out-Null
Write-Host "Backup salvo em $arquivo"
