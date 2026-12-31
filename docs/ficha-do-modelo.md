# Ficha do modelo

| | |
|---|---|
| **Tarefa** | indicar os temas de uma proposição pela ementa, entre os 32 da Câmara |
| **Tipo** | TF-IDF de palavras e pares com uma regressão logística por tema |
| **Tamanho** | 3,5 MB, em JSON e NPZ, sem pickle |
| **Treino** | 23.291 proposições de 2019 a 2023 |
| **Escolha dos limiares** | 4.661 proposições de 2024 |
| **Medição** | 6.783 proposições de 2025, usadas uma vez |

## Uso indicado

Triagem: separar o que chegou por assunto e avisar quem acompanha o tema. Em produção, o melhor uso é responder os casos seguros e mandar o resto para uma pessoa.

## Uso não indicado

- Decidir sozinho o destino de uma proposição.
- Classificar o texto completo, notícia ou discurso: o modelo só viu ementas.
- Avaliar mérito, constitucionalidade ou chance de aprovação.

## Desempenho em 2025

| Medida | Valor |
|---|---|
| micro-F1 | 0,678 (0,673 a 0,684) |
| macro-F1 | 0,592 (0,582 a 0,609) |
| Precisão | 0,733 |
| Revocação | 0,631 |
| Pelo menos um tema certo, entre as que receberam resposta | 96,8% |
| Todos os temas certos, sem sobra | 22,6% |

A distância entre o micro e o macro mostra que o modelo vai melhor nos temas comuns.

### Por tema

| Onde vai bem | F1 | Onde vai mal | F1 |
|---|---|---|---|
| Homenagens e Datas Comemorativas | 0,87 | Ciências Exatas e da Terra (3 casos) | 0,00 |
| Direito Penal e Processual Penal | 0,83 | Ciências Sociais e Humanas (8 casos) | 0,00 |
| Viação, Transporte e Mobilidade | 0,83 | Direito Constitucional (43 casos) | 0,28 |
| Educação | 0,79 | Direito e Justiça (300 casos) | 0,35 |
| Direitos Humanos e Minorias | 0,76 | Relações Internacionais (102 casos) | 0,41 |

Direito e Justiça tem caso de sobra para aprender. O problema ali é o rótulo: o tema serve para quase tudo que mexe em processo judicial, e a própria indexação varia.

### Cobertura

O modelo pode responder só quando está seguro. A segurança é a distância entre a probabilidade e o limiar do tema.

| Proposições respondidas | 100% | 90% | 80% | 70% | 50% | 30% |
|---|---|---|---|---|---|---|
| micro-F1 | 0,678 | 0,701 | 0,712 | 0,714 | 0,728 | 0,734 |

Quase todo o ganho vem de recusar os 20% mais incertos. Depois disso, calar mais custa caro e melhora pouco.

## Como foi avaliado

- **Divisão por ano.** Sorteio colocaria ementas repetidas nos dois lados: 6% delas têm uma cópia exata.
- **Limiares em 2024, nota em 2025.** O teste não participou de nenhuma escolha.
- **Intervalos por reamostragem**, com mil repetições. Comparação entre modelos é pareada, na mesma proposição.
- **Prova sem lotes.** Alguns gabinetes apresentam dezenas de propostas parecidas no mesmo dia. Sem essas 651, o micro-F1 é 0,680; só nelas, 0,660.
- **Duas regras simples ao lado**, para o número ter referência.

## Dados

Arquivos públicos da Câmara dos Deputados. O rótulo é o tema dado pela área de indexação da casa, com os vieses de quem indexa. Os nomes dos deputados ficam fora do treino.

## Riscos

- **Mudança de assunto.** Tema novo na sociedade chega sem exemplo. O comando `verbete monitorar` compara a entrada com o treino pelo PSI e pela parcela de palavras novas.
- **Probabilidade não calibrada.** O peso das classes foi balanceado, então o valor devolvido ordena os casos, mas não é a chance real de acerto.
- **Excesso de confiança de quem usa.** A API devolve as palavras que pesaram, para dar o que conferir.

## Manutenção

Treinar de novo quando fechar um ano ou quando o PSI dos temas passar de 0,25. O modelo novo só entra se ganhar do atual no mesmo teste.
