# 2. Montar a base com DuckDB e dbt

**Data:** 31/12/2026 · **Situação:** aceita

## Contexto

São cerca de 1 GB de CSV e perguntas analíticas. Um banco em servidor exigiria instalação, senha e hospedagem para um dado que cabe em um arquivo. Scripts soltos em pandas não deixam claro o que depende do quê, e o teste do dado acaba esquecido.

## Decisão

DuckDB como motor, em um arquivo local, e dbt para as transformações, com três camadas:

| Camada | O que guarda |
|---|---|
| prata | tipo certo, texto limpo, uma linha por chave, rejeitadas à parte |
| ouro | modelo estrela: dois fatos, quatro dimensões, duas pontes |
| marts | uma tabela pronta para cada pergunta |

## Consequências

- A base inteira é refeita do zero, com os testes, em menos de um minuto. Não há carga incremental porque ela não faz falta nesse tamanho.
- O SQL usa funções do DuckDB (`arg_min`, `union_by_name`). Levar para outro banco exige trocar o adaptador e rever esses trechos.
- Só um processo escreve na base por vez. Serve para carga agendada e não serve para gravação simultânea.
