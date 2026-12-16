# Processos do service desk

Este documento descreve como os chamados fluem neste help desk e quais termos de ITIL
aparecem no caminho. ITIL e um conjunto de boas praticas para gerenciar servicos de TI; aqui
usamos so o que um service desk de pequeno porte precisa no dia a dia.

## Glossario rapido

| Termo | Em palavras simples |
|---|---|
| **Incidente** | Algo que funcionava e parou (ou piorou). Objetivo: restaurar o servico o mais rapido possivel. Ex.: "internet fora". |
| **Requisicao de servico** | Pedido de algo previsto e rotineiro. Ex.: "criar conta para novo colaborador". Nao e falha. |
| **Problema** | Causa raiz de um ou mais incidentes. Ex.: o switch que reinicia sozinho e derruba a rede toda semana. Resolve-se a causa, nao so o sintoma. |
| **Mudanca** | Alteracao planejada em algo que ja esta em producao (nao coberta neste laboratorio). |
| **SLA** | Acordo de nivel de servico: o prazo prometido ao usuario. |
| **TTO** (tempo para atender) | Prazo ate a primeira acao de um tecnico no chamado. |
| **TTR** (tempo para resolver) | Prazo ate a solucao do chamado. |
| **Urgencia x impacto = prioridade** | Urgencia: quao rapido precisa. Impacto: quantas pessoas/areas atinge. O GLPI cruza os dois e calcula a prioridade (1 a 5). |
| **N1 / N2** | Niveis de atendimento. N1 recebe, classifica e resolve o simples; N2 investiga o tecnico. |
| **Base de conhecimento** | Artigos com solucoes conhecidas, para o N1 resolver sem escalar. |

## 1. Abertura

1. O usuario abre o chamado pelo portal (ou o atendente registra por telefone/e-mail).
2. Informa titulo, descricao, **tipo** (incidente ou requisicao) e **categoria**.
3. Informa **urgencia** e **impacto**; a **prioridade** e calculada.
4. Ao salvar, as regras de negocio do GLPI agem sozinhas:
   - a **categoria** define o grupo que recebe o chamado (N1 ou N2);
   - a **prioridade** define o SLA de atender e de resolver.

As regras estao em `config/servicedesk.toml` e sao aplicadas por `python -m glpi_setup configurar`.

## 2. Triagem (N1)

O N1 abre o chamado e confere:

- A categoria esta certa? Se nao, corrige (o grupo muda junto).
- Faltam informacoes? Registra uma pergunta ao usuario e o chamado fica **pendente** (o relogio do SLA para).
- Existe artigo na base de conhecimento? Se sim, aplica e resolve.
- E varios chamados iguais ao mesmo tempo? Registra como incidente principal e liga os demais a ele.

## 3. Escalonamento N1 para N2

Escala quando o N1 seguiu o roteiro e nao resolveu, ou quando a categoria ja pertence ao N2.

1. Registra no chamado tudo o que foi testado (para o N2 nao repetir).
2. Troca o grupo atribuido para **N2 - Suporte Tecnico**.
3. Mantem o usuario informado: "seu chamado foi encaminhado ao suporte tecnico".

O SLA continua correndo; o escalonamento nao reinicia o prazo.

## 4. Incidente x requisicao x problema

```mermaid
flowchart TD
    A["Chamado novo"] --> B{"Algo parou de funcionar?"}
    B -- Sim --> C["Incidente: restaurar o servico"]
    B -- Nao --> D["Requisicao: executar o pedido padrao"]
    C --> E{"Voltou a acontecer<br/>ou afeta muita gente?"}
    E -- Sim --> F["Abrir Problema: achar a causa raiz"]
    E -- Nao --> G["Resolver e encerrar"]
    D --> G
```

- **Incidente**: o foco e voltar a funcionar (inclusive com contorno provisorio).
- **Problema**: o foco e descobrir por que acontece. No GLPI, abra um *Problema* e vincule os
  incidentes relacionados. A solucao definitiva vira artigo na base de conhecimento.
- **Requisicao**: segue um roteiro conhecido, normalmente com prazos maiores.

## 5. Encerramento

1. O tecnico registra a **solucao** (o que foi feito, nao so "resolvido").
2. O chamado vai para **Solucionado**; o usuario tem alguns dias para recusar se o problema continuar.
3. Sem recusa, o GLPI **fecha** o chamado automaticamente.
4. Se a solucao serve para outros casos, o tecnico cria ou atualiza um **artigo** na base de conhecimento.

## 6. Pesquisa de satisfacao

Ao fechar, o GLPI pode enviar uma pesquisa curta (nota de 1 a 5 e comentario). Para ativar:
*Configurar > Entidades > (entidade) > aba Pesquisa de satisfacao*, escolha o tipo
(chamados fechados) e a taxa de envio. As notas aparecem em *Ferramentas > Pesquisas de satisfacao*
e servem para acompanhar a qualidade do atendimento. Nao vem ativada no laboratorio porque depende
de e-mail configurado.

## 7. Indicadores para acompanhar

- Chamados por categoria (onde esta a dor?).
- Chamados que estouraram o SLA, por grupo.
- Tempo medio de atendimento e de resolucao.
- Percentual resolvido no N1 (quanto maior, melhor a base de conhecimento).
- Nota media da pesquisa de satisfacao.

No GLPI: *Ferramentas > Relatorios* e *Assistencia > Estatisticas*.
