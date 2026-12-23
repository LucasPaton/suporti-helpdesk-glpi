# Versao PowerShell de teste_ponta_a_ponta.sh: sobe o GLPI, configura duas vezes e confere pela API.
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

function Invoke-Etapa([scriptblock]$Comando) {
  & $Comando
  if ($LASTEXITCODE -ne 0) { throw "falhou: $Comando (codigo $LASTEXITCODE)" }
}

Invoke-Etapa { docker compose up -d --wait --wait-timeout 600 }
& "$PSScriptRoot\habilitar_api.ps1"

Write-Host "== Primeira configuracao"
Invoke-Etapa { python -m glpi_setup configurar }
Write-Host "== Segunda configuracao (nao pode criar nada)"
$segunda = python -m glpi_setup configurar
if ($LASTEXITCODE -ne 0) { throw "segunda configuracao falhou" }
$segunda | Write-Host
if ($segunda | Where-Object { $_ -match '^  criado' }) {
  throw "a segunda execucao criou itens (nao e idempotente)"
}

Write-Host "== Conferencia pela API"
Invoke-Etapa { python -m glpi_setup verificar }
Write-Host "Teste de ponta a ponta OK"
