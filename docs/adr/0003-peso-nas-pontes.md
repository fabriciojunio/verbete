# 3. Dividir o peso quando a proposição tem vários temas ou autores

**Data:** 31/12/2026 · **Situação:** aceita

## Contexto

Uma proposição tem em média 2,1 temas e pode ter dezenas de autores. Ao juntar o fato com as duas pontes, cada linha se multiplica e qualquer soma por partido fica inflada.

## Decisão

Cada ponte guarda um peso que soma 1 por proposição. Contagem de proposições de um tema usa `count(*)`. Participação de um partido usa a soma do peso.

## Consequências

- O total por partido volta ao total da Câmara. O teste `peso_soma_um` garante isso a cada carga.
- "20 projetos" de um partido pode ser fração de projetos assinados com outros. O painel avisa quando o número é dividido.
