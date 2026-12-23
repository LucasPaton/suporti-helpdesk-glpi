<p align="center"><img src="docs/banner.svg" width="100%" alt="SuporTI: chamados com N1/N2, SLA e base de conhecimento no GLPI"></p>

<p align="center">
  <a href="https://github.com/LucasPaton/suporti-helpdesk-glpi/actions/workflows/ci.yml"><img src="https://github.com/LucasPaton/suporti-helpdesk-glpi/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/GLPI%2010.0.28-0C2D48?style=flat-square" alt="GLPI 10.0.28">
  <img src="https://img.shields.io/badge/MariaDB%2010.11-0C2D48?style=flat-square&logo=mariadb&logoColor=60A5FA" alt="MariaDB 10.11">
  <img src="https://img.shields.io/badge/Docker%20Compose-0C2D48?style=flat-square&logo=docker&logoColor=60A5FA" alt="Docker Compose">
  <img src="https://img.shields.io/badge/Python%203.12-0C2D48?style=flat-square&logo=python&logoColor=60A5FA" alt="Python 3.12">
</p>

**Um service desk que nasce organizado: o desenho ITIL fica num arquivo versionado e é aplicado no GLPI pela API.**
Categorias, grupos N1 e N2, regras de atribuição, SLA em horário comercial e base de conhecimento saem de
`config/servicedesk.toml`. Sobe com Docker Compose e o CI prova, a cada push, que rodar de novo não duplica nada.

**[Arquitetura](#arquitetura) · [Como rodar](#como-rodar) · [Processos de atendimento](docs/processos.md) · [Testes e CI](#testes-e-ci)**

![Fila de chamados no GLPI em português: tipo, prioridade, categoria, grupo N1 ou N2 e prazo de solução](docs/chamados-glpi.png)

## Visão geral

Ambiente de help desk que sobe com um comando e já nasce organizado segundo o ITIL:

- **GLPI 10** (imagem oficial) com **MariaDB**, instalado automaticamente, sem o assistente web;
- **categorias** de chamado (Acesso e senhas, Rede e internet, Hardware, Sistemas, Solicitação de serviço);
- grupos **N1** (service desk) e **N2** (suporte técnico) e **regras de atribuição** por categoria;
- **SLA** de atender e resolver por prioridade, contado em **horário comercial**;
- **base de conhecimento** com artigos de exemplo e alguns **chamados** (incidentes e requisições);
- tudo aplicado pela **API REST** do GLPI por um script Python **idempotente**: rodar de novo não duplica nada;
- **backup** e restauração do banco, e documentação dos [processos](docs/processos.md).

## O que o projeto demonstra

- Processo de atendimento ITIL: incidente x requisição, triagem, escalonamento N1 → N2 e encerramento ([processos](docs/processos.md)).
- Configuração como código: o script aplica tudo pela API REST e é idempotente.
- SLA de atender e de resolver por prioridade, contado em horário comercial, aplicado por regra de negócio.
- Interface do GLPI em português, com uma paleta própria nas cores do projeto (`glpi/suporti.scss`).
- Backup e restauração do banco.

Cada chamado de exemplo recebe o grupo pela categoria e o prazo pela prioridade:

![Chamado de rede atribuído ao N2 com os prazos de SLA calculados](docs/sla-glpi.png)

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
| Configuração | `config/servicedesk.toml` | Calendário, SLA, grupos, categorias, artigos, chamados de exemplo e interface (idioma e paleta) |
| Paleta | `glpi/suporti.scss` | Cores do projeto no GLPI, montada em `css/palettes/` |
| Script | `glpi_setup/` | Lê e valida o TOML, monta as chamadas e aplica pela API sem duplicar |
| API | `scripts/habilitar_api.sh` | Liga a API REST, libera o acesso de fora do container e define as colunas da lista de chamados |
| Backup | `scripts/backup.sh`, `scripts/restaurar.sh` | Dump compactado do banco e restauração |
| Processos | `docs/processos.md` | Abertura, triagem, escalonamento, incidente x requisição x problema, encerramento |
| Teste ponta a ponta | `scripts/teste_ponta_a_ponta.sh` | Sobe tudo, configura duas vezes, confere pela API e abre um chamado |

## Como rodar

Requisitos: Docker com Docker Compose e Python 3.12.

```bash
git clone https://github.com/LucasPaton/suporti-helpdesk-glpi.git
cd suporti-helpdesk-glpi
docker compose up -d --wait        # a primeira vez leva alguns minutos (instalação automática)
./scripts/habilitar_api.sh
python -m glpi_setup configurar
```

No Windows (PowerShell), cada script tem uma versão `.ps1` ao lado: `.\scripts\habilitar_api.ps1`,
`.\scripts\teste_ponta_a_ponta.ps1`, `.\scripts\backup.ps1` e `.\scripts\restaurar.ps1 <arquivo>`.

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

## Testes e CI

```bash
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/ruff check . && .venv/bin/pytest
```

Os testes unitários usam uma API simulada em memória e cobrem validação da configuração, montagem das chamadas e idempotência. O job de ponta a ponta do GitHub Actions sobe o Docker Compose, roda a configuração duas vezes (a segunda não pode criar nada), confere categorias, grupos, SLAs e artigos pela API, abre um chamado e confere categoria, grupo e SLA aplicados (depois apaga esse chamado de teste). O mesmo job tira as capturas do README com Playwright.

## Decisões técnicas

- **Imagem oficial `glpi/glpi` com tag fixa (10.0.28)**: mantida pelo projeto GLPI, instala o banco sozinha a partir das variáveis `GLPI_DB_*`. A tag fixa evita surpresas de atualização.
- **Configuração como código**: o desenho do service desk vive em um TOML revisável no Git, não em cliques na interface.
- **Idempotência por nome**: cada item é procurado pelo nome antes de criar. Simples e suficiente para o laboratório (itens existentes não são atualizados).
- **Atribuição e SLA por regras de negócio do GLPI**: a categoria define o grupo; a prioridade (urgência x impacto) define o SLA.
- **Cliente HTTP só com biblioteca padrão**: sem dependências de execução, só `pytest` e `ruff` no desenvolvimento.
- **API habilitada por SQL no setup**: o GLPI não tem comando para isso, e o app token fica criptografado no banco; por isso o laboratório usa login e senha da API, sem app token.

## Limitações e próximos passos

- Alertas de violação de SLA por e-mail (depende de servidor de e-mail).
- Pesquisa de satisfação ativada por padrão.
- Autenticação por token de usuário e app token na API.
- Relatórios salvos (chamados por categoria e por tempo de atendimento) e integração com LDAP.

## Autor

Lucas Paton · [LinkedIn](https://www.linkedin.com/in/lucas-paton-120620268) · [GitHub](https://github.com/LucasPaton)
