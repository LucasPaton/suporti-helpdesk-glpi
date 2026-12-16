#!/usr/bin/env bash
# Teste de ponta a ponta: sobe o GLPI, configura duas vezes e confere tudo pela API.
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose up -d --wait --wait-timeout 600
./scripts/habilitar_api.sh

echo "== Primeira configuracao"
python -m glpi_setup configurar | tee /tmp/primeira.txt
echo "== Segunda configuracao (nao pode criar nada)"
python -m glpi_setup configurar | tee /tmp/segunda.txt
if grep -q "^  criado" /tmp/segunda.txt; then
  echo "ERRO: a segunda execucao criou itens (nao e idempotente)" >&2
  exit 1
fi

echo "== Conferencia pela API"
python -m glpi_setup verificar
echo "Teste de ponta a ponta OK"
