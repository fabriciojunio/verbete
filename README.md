# Verbete

*[Read this in English](README.en.md)*

O que a Câmara dos Deputados propõe, vota e aprova, em uma base analítica testada, um painel e um modelo que lê a ementa e indica o tema.

**[Abrir o painel](https://fabriciojunio.github.io/verbete/)** · dados públicos de 2019 a 2026, base de 30/12/2026

![Painel do Verbete](docs/imagens/painel.png)

## O que os dados mostram

- **De cada 100 projetos de lei de deputados, 2,3 viram lei em seis anos.** Quando quem propõe é o Executivo, são 42.
- **Projeto assinado por três partidos ou mais vira lei em 11% dos casos;** com um partido só, em 1,7%. É associação, não causa.
- **O PL votou com o governo em 94% das vezes em 2022 e em 39% em 2023.** O PT fez o caminho inverso, de 29% para 97%.
- **Dois gabinetes apresentaram 939 das 953 propostas de 17/07/2026.** O pico do ano não foi da Câmara toda.
- **6 em cada 100 propostas de 2019 a 2023 repetem a ementa de outra, palavra por palavra.** Por isso o modelo é dividido por ano, e não por sorteio.

## Como funciona

```mermaid
flowchart LR
  A[Arquivos anuais<br>da Câmara] -->|ETag e SHA-256| B[(bruta)]
  B -->|dbt| C[(prata)] --> D[(ouro<br>modelo estrela)] --> E[(marts)]
  E --> F[Painel]
  D --> G[Treino e avaliação] --> H[Modelo sem pickle] --> I[API]
  H --> J[Monitoramento]
```

| Parte | O que tem | Onde |
|---|---|---|
| Carga | 48 arquivos, 1,1 GB, baixados só quando mudam | [`verbete/adaptadores/arquivos.py`](verbete/adaptadores/arquivos.py) |
| Transformação | 21 modelos em SQL e 66 testes de dados com dbt e DuckDB | [`transformacao/`](transformacao) |
| Análises em SQL | sete perguntas com janelas, coortes, pares e conjuntos de agrupamento | [`analises/`](analises) |
| Estatística | intervalo por reamostragem, sobrevivência com riscos concorrentes, PSI | [`verbete/dominio/`](verbete/dominio) |
| Modelo | TF-IDF com regressão logística por tema, 32 temas | [`verbete/aplicacao/`](verbete/aplicacao) |
| API | classificação com motivo, em contêiner sem privilégio | [`verbete/interface/api.py`](verbete/interface/api.py) |
| Painel | 10 gráficos com tabela, teclado, celular e tema escuro | [`painel/`](painel) |

## O modelo

Treinado com propostas de 2019 a 2023, com limiares escolhidos em 2024 e medido uma vez em 6.783 propostas de 2025.

| Método | micro-F1 (intervalo de 95%) | macro-F1 |
|---|---|---|
| Chutar os temas mais comuns | 0,243 (0,237 a 0,250) | 0,027 |
| Procurar o nome do tema na ementa | 0,291 (0,285 a 0,297) | 0,249 |
| **Modelo treinado** | **0,678 (0,673 a 0,684)** | **0,592** |

- **Se mantém no tempo:** treinado só com o passado de cada ano, fica entre 0,64 e 0,68 de 2022 a 2026. Em 2021, com menos dado no treino, foi 0,58.
- **Vazamento medido:** usar as palavras-chave da Câmara daria mais 0,057. Elas são escritas por quem define o tema e não existem quando a proposta chega, então ficam fora.
- **Saber calar:** respondendo só os 80% em que está mais seguro, o F1 sobe para 0,712.
- **Não depende de lote:** sem as 651 propostas que chegaram dezenas de uma vez, a nota fica em 0,680.
- **Onde falha:** Direito Constitucional (0,28) e Direito e Justiça (0,35). Dois temas com menos de 10 casos ficam em zero.

Limites e uso indicado estão na [ficha do modelo](docs/ficha-do-modelo.md).

## Como rodar

Precisa de Python 3.11 ou mais novo e de 1,5 GB livres.

```bash
pip install --require-hashes -r requisitos/dev.txt && pip install --no-deps -e .
verbete carregar        # baixa os arquivos da Câmara
verbete transformar     # monta a base e roda os testes de dados
verbete treinar         # treina, mede e guarda o modelo
verbete classificar "Institui o piso salarial dos profissionais de enfermagem"
```

Para ver sem baixar nada, use a amostra que vem no repositório: `verbete transformar --bronze testes/dados/bronze`.

A API sobe com `verbete servir` ou `docker compose up`:

```bash
curl -s localhost:8000/v1/classificar -H 'content-type: application/json' \
  -d '{"ementas": ["Obriga hospitais a informar a fila de cirurgias"]}'
```

## Testes

```bash
pytest testes --cov          # 195 testes, 97% de cobertura
(cd painel && node --test)   # funções dos gráficos e contraste
bash testes/pentest.sh http://127.0.0.1:8000
```

Um dos testes monta a base de verdade com uma amostra real e segue até a resposta da API. O pentest ataca o servidor em execução e já achou uma falha que os testes em memória não viam: está no [relatório de segurança](docs/seguranca.md).

## Documentação

- [Dicionário de dados](docs/dicionario-de-dados.md), com os campos que costumam ser lidos errado
- [Decisões de arquitetura](docs/adr), com o custo de cada uma
- [Ficha do modelo](docs/ficha-do-modelo.md) e [relatório de segurança](docs/seguranca.md)
- [Design do painel](DESIGN.md) e [histórico de versões](CHANGELOG.md)
- [A primeira versão](https://github.com/fabriciojunio/verbete/tree/v0.1.0), com 4.500 projetos

## Limitações

- O modelo lê só a ementa, não o texto completo da proposta.
- Projeto apensado conta como encerrado, mesmo que o projeto principal vire lei.
- Situação não informada pela Câmara (7% da base) fica fora da chance de virar lei.
- O painel é atualizado à mão. A carga semanal só confere se a origem mudou.

## Autor

Fabrício Júnio · [GitHub](https://github.com/fabriciojunio) · [LinkedIn](https://www.linkedin.com/in/fabricio-junio-dias)

Dados da Câmara dos Deputados, de uso livre com citação da fonte. Código sob licença [MIT](LICENSE).
