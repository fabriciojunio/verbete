# Design do painel

> Valores visuais só em [`painel/tokens.css`](painel/tokens.css). Aqui ficam o motivo e as regras.

## 1. Visão geral

- **Produto:** painel que mostra o que a Câmara propõe, vota e aprova.
- **Quem usa:** jornalista, assessor, estudante e quem acompanha política sem saber estatística.
- **Onde usa:** computador para explorar, celular para conferir um número.
- **Tarefa principal:** achar um número e saber de onde ele veio.
- **É:** direto, legível, neutro. **Não é:** partidário, decorado, alarmista.
- **Princípios:** o título diz o que o gráfico mostra; todo gráfico tem a tabela; o limite do dado aparece junto do dado.

## 2. De onde vem o visual

- **Referência:** o painel eletrônico do Plenário, escuro e com números claros, e o verde do carpete que dá nome ao Salão Verde.
- **Assinatura:** o placar no topo, com um único número grande.
- **Ficou de fora:** verde e amarelo de bandeira, brasão, foto de deputado e cor de partido. Cor de partido induz leitura e muda a cada fusão.

## 3. Cores

| Token | De onde vem | Para que serve | Nunca usar para |
|---|---|---|---|
| `--board` | painel eletrônico | topo e balão de leitura | fundo de gráfico |
| `--series-1` | verde do Salão | série principal | dizer que algo é bom |
| `--series-2` a `--series-4` | contraste com a primeira | séries de comparação, nessa ordem | partido fixo |
| `--ramp-0` a `--ramp-5` | tons do mesmo verde | quantidade no mapa | categoria |
| `--quiet` | cinza do fundo | contexto | série que precisa ser lida |

- Contraste conferido no CI por [`painel/contraste.json`](painel/contraste.json), nos dois temas.
- A ordem das séries foi testada para daltonismo: vizinhas sempre se distinguem.
- Partido nunca tem cor própria. Quem o identifica é o nome.

## 4. Tipografia

Fontes do sistema, sem download: a página abre rápido e não avisa terceiros sobre o visitante. Os números do placar usam a condensada do sistema, que lembra o painel eletrônico. Tabela e eixo usam algarismos de largura igual.

## 5. Layout

- Escala de 4px. Uma coluna no celular, duas a partir de 960px.
- Filtro sempre acima do que ele altera.
- Conferido em 320, 390, 1280 e 1440px, nos temas claro e escuro.

## 6. Gráficos

- Linha para tempo, barra para comparar, mapa para tema por ano, halteres para dois momentos do mesmo partido. Nunca dois eixos verticais.
- Faixa de incerteza sempre que o número é estimativa do modelo.
- Leitura por mouse, toque e teclado. Nas linhas, as setas percorrem os meses.
- Eixo começa no zero.

## 7. Voz

| Situação | Assim | Assim não |
|---|---|---|
| Título | Chance de virar lei, por quem propôs | Análise de sobrevivência |
| Limite do dado | Do Senado, só chegam à Câmara os projetos que ele já aprovou | Viés de seleção na amostra |
| Falha | Os dados não carregaram. Recarregue a página para tentar de novo | Ocorreu um erro |
| Vazio | Nenhum partido tem votos suficientes nos dois anos. Escolha outro par | Sem dados |
