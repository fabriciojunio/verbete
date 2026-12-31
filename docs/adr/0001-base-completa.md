# 1. Trocar a amostra da API pelos arquivos anuais

**Data:** 31/12/2026 · **Situação:** aceita

## Contexto

A API devolve uma proposição por vez. A primeira versão pediu as 1.500 primeiras de cada ano, em ordem de identificador. O identificador cresce com o tempo, então a amostra de 2024 terminava no começo de maio: o resto do ano não existia para o modelo.

## Decisão

Ler os arquivos anuais em CSV que a Câmara publica e refaz toda madrugada. A base passa de 4.500 para 41.394 proposições, de 2019 a 2026.

## Consequências

- O treino foi de 2.396 para 23.291 proposições.
- No mesmo teste de 2025, a base completa ganha 0,051 de micro-F1 sobre a seleção antiga aplicada aos seis anos, com intervalo de 95% de 0,046 a 0,055.
- A maior parte do ganho é volume. Com 5.822 proposições sorteadas de todo o período o F1 já é 0,632, contra 0,628 das 7.500 escolhidas pela ordem antiga: menos dado, mais bem distribuído, empata com mais dado concentrado no começo do ano.
- A carga passa a ocupar cerca de 1 GB em disco e precisa de controle de versão dos arquivos. Isso virou o manifesto com SHA-256 e ETag.
