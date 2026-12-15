# Help desk com GLPI seguindo ITIL

> Em construção.

## Objetivo
Montar um help desk completo com **GLPI** em Docker e configurá-lo seguindo boas práticas de **ITIL**: catálogo de serviços, categorias, níveis de atendimento (N1 e N2), **SLA**, base de conhecimento e relatórios.

## Tecnologias previstas
- GLPI 10 e MariaDB em Docker Compose
- Backup automático do banco
- Scripts de carga inicial pela API REST do GLPI (Python)
- Documentação dos processos: abertura, triagem, escalonamento e encerramento de chamados

## Roteiro
- [ ] GLPI e banco subindo com Docker Compose
- [ ] Categorias, grupos N1 e N2 e regras de atribuição
- [ ] SLA por prioridade e alertas de violação
- [ ] Base de conhecimento com artigos de exemplo
- [ ] Carga de dados de exemplo pela API
- [ ] Relatórios de chamados por categoria e por tempo de atendimento
