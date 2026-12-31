# Dicionário de dados

Fonte: arquivos anuais dos [Dados Abertos da Câmara dos Deputados](https://dadosabertos.camara.leg.br/swagger/api.html?tab=staticfile), 2019 a 2026, base de 30/12/2026. Tipos: PL, PLP e PEC.

## Modelo estrela

```mermaid
erDiagram
  fato_proposicao }o--|| dim_tempo : "apresentada em"
  fato_proposicao }o--|| dim_situacao : "está em"
  fato_proposicao ||--o{ ponte_proposicao_tema : ""
  ponte_proposicao_tema }o--|| dim_tema : ""
  fato_proposicao ||--o{ ponte_proposicao_autoria : ""
  ponte_proposicao_autoria }o--|| dim_autoria : ""
  fato_voto_partido }o--|| dim_tempo : "votada em"
```

| Tabela | Uma linha é | Linhas |
|---|---|---|
| `ouro.fato_proposicao` | uma proposição apresentada no próprio ano | 41.394 |
| `ouro.fato_voto_partido` | um partido em uma votação nominal do Plenário | 70.959 |
| `ouro.ponte_proposicao_tema` | um tema de uma proposição, com peso | 87.924 |
| `ouro.ponte_proposicao_autoria` | uma combinação de autoria de uma proposição, com peso | 63.587 |
| `ouro.dim_tema` | um dos 32 temas oficiais | 32 |
| `ouro.dim_autoria` | tipo de autor, partido e estado | 641 |

## Campos que costumam ser lidos errado

| Campo | Cuidado |
|---|---|
| `fato_proposicao.dias_observados` | dias até o último andamento. Só é duração completa quando a situação está encerrada |
| `fato_proposicao.regime` | é o regime de hoje. Urgência é dada a quem já está perto de ser votado, então ela não explica o resultado |
| `dim_situacao.desfecho` | agrupamento do projeto, feito em `transformacao/seeds/situacoes.csv`. A Câmara não publica essa coluna |
| `dim_autoria.partido` | partido na data da assinatura, com nomes antigos unificados em `seeds/partidos.csv` |
| `ponte_*.peso` | soma 1 por proposição. Ver a [decisão 3](adr/0003-peso-nas-pontes.md) |
| `fato_voto_partido.coesao` | índice de Rice: diferença entre sim e não dividida pelo total. Obstrução e abstenção não entram |
| `mart_partido_tema.indice_de_foco` | 1 é a média da Câmara. Só aparece com 200 projetos do partido e 10 no tema |

## O que ficou de fora, e onde ver

| Caso | Quantidade | Onde |
|---|---|---|
| proposição sem ementa | 1 | `prata.prata_rejeitadas` |
| data de apresentação anterior ao ano da numeração | 434 | prata tem, `fato_proposicao` não |
| votação simbólica | sem registro de voto | não entra na prata |
| votação em que a soma por partido difere do placar | 3 de 3.147 | teste `votos_batem_com_o_placar` |

## Testes de dados

O `verbete transformar` roda os modelos e todos os testes. A carga falha se: uma chave se repetir, uma ligação apontar para o vazio, o peso não somar 1, um ano vier com menos de 40% do volume mediano, a rejeição passar de 0,1%, aparecer coluna com nome de pessoa ou a taxa acumulada diminuir com o tempo.
