# Versao PowerShell de restaurar.sh
# Uso: .\scripts\restaurar.ps1 backups\glpi-AAAAMMDD-HHMMSS.sql.gz
# ATENCAO: substitui o conteudo atual do banco.
param([Parameter(Mandatory = $true)][string]$Arquivo)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path $Arquivo -PathType Leaf)) { throw "arquivo nao encontrado: $Arquivo" }
$Arquivo = (Resolve-Path $Arquivo).Path
Set-Location (Join-Path $PSScriptRoot '..')

docker compose cp $Arquivo db:/tmp/restaurar.sql.gz
if ($LASTEXITCODE -ne 0) { throw "falha ao copiar o backup (codigo $LASTEXITCODE)" }
docker compose exec -T db sh -c 'gunzip -c /tmp/restaurar.sql.gz | mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" "$MARIADB_DATABASE" && rm -f /tmp/restaurar.sql.gz'
if ($LASTEXITCODE -ne 0) { throw "falha ao restaurar (codigo $LASTEXITCODE)" }
Write-Host "Backup restaurado de $Arquivo"
