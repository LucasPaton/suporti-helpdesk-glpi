# Balcão

**Help desk com GLPI seguindo ITIL**: o balcão de atendimento da TI, do chamado aberto ao encerrado.

**Service desk completo com GLPI 10 em Docker**, configurado como código: categorias, grupos N1 e N2, SLA e base de conhecimento saem de um arquivo versionado.

[![CI](https://github.com/LucasPaton/balcao-helpdesk-glpi/actions/workflows/ci.yml/badge.svg)](https://github.com/LucasPaton/balcao-helpdesk-glpi/actions/workflows/ci.yml)
![GLPI](https://img.shields.io/badge/GLPI-10.0.28-1A5A8A)
![MariaDB](https://img.shields.io/badge/MariaDB-10.11-003545?logo=mariadb&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)

## Sobre

Ambiente de help desk que sobe com um comando e já nasce organizado segundo o ITIL:

- **GLPI 10** (imagem oficial) com **MariaDB**, instalado automaticamente, sem o assistente web;
- **categorias** de chamado (Acesso e senhas, Rede e internet, Hardware, Sistemas, Solicitação de serviço);
- grupos **N1** (service desk) e **N2** (suporte técnico) e **regras de atribuição** por categoria;
- **SLA** de atender e resolver por prioridade, contado em **horário comercial**;
- **base de conhecimento** com artigos de exemplo e alguns **chamados** (incidentes e requisições);
- tudo aplicado pela **API REST** do GLPI por um script Python **idempotente**: rodar de novo não duplica nada;
- **backup** e restauração do banco, e documentação dos [processos](docs/processos.md).

![Lista de chamados no GLPI](docs/chamados-glpi.png)

## Arquitetura

```mermaid
flowchart LR
    CFG["config/servicedesk.toml"] --> S["python -m glpi_setup"]
    S -- "API REST" --> G["GLPI 10<br/>:8080"]
    G --> DB[("MariaDB")]
    B["backup.sh / serviço backup"] -- "mariadb-dump" --> DB
    B --> F["backups/*.sql.gz"]
    U["Usuário / técnico"] --> G
```

| Parte | Arquivo | Papel |
|---|---|---|
| Ambiente | `docker-compose.yml` | GLPI, MariaDB e serviço opcional de backup diário |
| Configuração | `config/servicedesk.toml` | Calendário, SLA, grupos, categorias, artigos e chamados de exemplo |
| Script | `glpi_setup/` | Lê e valida o TOML, monta as chamadas e aplica pela API sem duplicar |
| API | `scripts/habilitar_api.sh` | Liga a API REST e libera o acesso de fora do container |
| Backup | `scripts/backup.sh`, `scripts/restaurar.sh` | Dump compactado do banco e restauração |
| Processos | `docs/processos.md` | Abertura, triagem, escalonamento, incidente x requisição x problema, encerramento |
| Teste ponta a ponta | `scripts/teste_ponta_a_ponta.sh` | Sobe tudo, configura duas vezes, confere pela API e abre um chamado |

## Como rodar

Requisitos: Docker com Docker Compose e Python 3.12.

```bash
git clone https://github.com/LucasPaton/balcao-helpdesk-glpi.git
cd balcao-helpdesk-glpi
docker compose up -d --wait        # a primeira vez leva alguns minutos (instalação automática)
./scripts/habilitar_api.sh
python -m glpi_setup configurar
```

| Serviço | Endereço | Acesso do laboratório |
|---|---|---|
| GLPI | <http://localhost:8080> | `glpi` / `glpi` (super-admin); o GLPI também traz `tech`, `normal` e `post-only` |

> Estas são as senhas padrão do laboratório. Fora dele, copie `.env.example` para `.env`, troque as senhas
> do banco, mude a senha dos usuários padrão do GLPI e não exponha a porta publicamente.

Conferir tudo de uma vez: `./scripts/teste_ponta_a_ponta.sh`.

### Backup e restauração

```bash
./scripts/backup.sh                                    # gera backups/glpi-AAAAMMDD-HHMMSS.sql.gz
./scripts/restaurar.sh backups/glpi-AAAAMMDD-HHMMSS.sql.gz
docker compose --profile backup up -d backup           # opcional: backup automático a cada 24 h
```

A restauração substitui o conteúdo atual do banco.

## Decisões

- **Imagem oficial `glpi/glpi` com tag fixa (10.0.28)**: mantida pelo projeto GLPI, instala o banco sozinha a partir das variáveis `GLPI_DB_*`. A tag fixa evita surpresas de atualização.
- **Configuração como código**: o desenho do service desk vive em um TOML revisável no Git, não em cliques na interface.
- **Idempotência por nome**: cada item é procurado pelo nome antes de criar. Simples e suficiente para o laboratório (itens existentes não são atualizados).
- **Atribuição e SLA por regras de negócio do GLPI**: a categoria define o grupo; a prioridade (urgência x impacto) define o SLA.
- **Cliente HTTP só com biblioteca padrão**: sem dependências de execução, só `pytest` e `ruff` no desenvolvimento.
- **API habilitada por SQL no setup**: o GLPI não tem comando para isso, e o app token fica criptografado no banco; por isso o laboratório usa login e senha da API, sem app token.

## Testes

```bash
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/ruff check . && .venv/bin/pytest
```

Os testes unitários usam uma API simulada em memória e cobrem validação da configuração, montagem das chamadas e idempotência. O job de ponta a ponta do GitHub Actions sobe o Docker Compose, roda a configuração duas vezes (a segunda não pode criar nada), confere categorias, grupos, SLAs e artigos pela API, abre um chamado e confere categoria, grupo e SLA aplicados.

## Próximos passos

- Alertas de violação de SLA por e-mail (depende de servidor de e-mail).
- Pesquisa de satisfação ativada por padrão.
- Autenticação por token de usuário e app token na API.
- Relatórios salvos (chamados por categoria e por tempo de atendimento) e integração com LDAP.
