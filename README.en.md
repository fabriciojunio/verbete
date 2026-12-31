# Verbete

*[Leia em português](README.md)*

What Brazil's Chamber of Deputies proposes, votes and passes: a tested analytical database, a dashboard, and a model that reads a bill's summary and names its topics.

**[Open the dashboard](https://fabriciojunio.github.io/verbete/)** (in Portuguese) · public data from 2019 to 2026, as of 30 December 2026

![Verbete dashboard](docs/imagens/painel.png)

## What the data shows

- **Out of 100 bills written by deputies, 2.3 become law within six years.** For bills sent by the Executive, it is 42.
- **Bills signed by three or more parties become law in 11% of cases;** with a single party, 1.7%. This is association, not cause.
- **The PL party voted with the government 94% of the time in 2022 and 39% in 2023.** The PT party went the other way, from 29% to 97%.
- **Two offices filed 939 of the 953 bills of 17 July 2026.** The peak of the year did not come from the whole Chamber.
- **6 in every 100 bills from 2019 to 2023 repeat another bill's summary word for word.** That is why the model is split by year, not at random.

## How it works

| Part | What it has | Where |
|---|---|---|
| Ingestion | 48 files, 1.1 GB, downloaded only when they change (ETag and SHA-256) | [`verbete/adaptadores/arquivos.py`](verbete/adaptadores/arquivos.py) |
| Transformation | 21 SQL models and 66 data tests with dbt and DuckDB, star schema | [`transformacao/`](transformacao) |
| SQL analysis | seven questions with window functions, cohorts, self-joins and grouping sets | [`analises/`](analises) |
| Statistics | bootstrap intervals, survival with competing risks, PSI | [`verbete/dominio/`](verbete/dominio) |
| Model | TF-IDF with one logistic regression per topic, 32 topics | [`verbete/aplicacao/`](verbete/aplicacao) |
| API | classification with the reason, in an unprivileged container | [`verbete/interface/api.py`](verbete/interface/api.py) |
| Dashboard | 10 charts with data tables, keyboard, mobile and dark theme | [`painel/`](painel) |

## The model

Trained on bills from 2019 to 2023, thresholds chosen on 2024, measured once on 6,783 bills from 2025.

| Method | micro-F1 (95% interval) | macro-F1 |
|---|---|---|
| Guess the most common topics | 0.243 (0.237 to 0.250) | 0.027 |
| Look for the topic name in the summary | 0.291 (0.285 to 0.297) | 0.249 |
| **Trained model** | **0.678 (0.673 to 0.684)** | **0.592** |

- **It holds over time:** trained only on each year's past, it stays between 0.64 and 0.68 from 2022 to 2026. In 2021, with less training data, it was 0.58.
- **Measured leakage:** the Chamber's own keywords would add 0.057. They are written by the same people who assign the topic and do not exist when a bill arrives, so they stay out.
- **Knowing when not to answer:** answering only the 80% it is most sure about raises F1 to 0.712.
- **It does not depend on batches:** without the 651 bills that arrived dozens at a time, the score is 0.680.
- **Where it fails:** Constitutional Law (0.28) and Law and Justice (0.35). Two topics with fewer than 10 cases score zero.

## Running it

You need Python 3.11 or newer and 1.5 GB of free disk space.

```bash
pip install --require-hashes -r requisitos/dev.txt && pip install --no-deps -e .
verbete carregar        # download the Chamber's files
verbete transformar     # build the database and run the data tests
verbete treinar         # train, measure and save the model
verbete classificar "Institui o piso salarial dos profissionais de enfermagem"
```

To try it without downloading anything, use the bundled sample: `verbete transformar --bronze testes/dados/bronze`.

Start the API with `verbete servir` or `docker compose up`.

## Tests

```bash
pytest testes --cov          # unit, integration and end to end
(cd painel && node --test)   # chart functions
bash testes/pentest.sh http://127.0.0.1:8000
```

One test builds the real database from a real sample and follows it to the API response. The penetration test attacks the running server and has already found a flaw that in-memory tests could not see; it is in the [security report](docs/seguranca.md) (in Portuguese).

## Limitations

- The model reads only the summary, not the full text of the bill.
- A bill attached to another one counts as closed, even if the main bill becomes law.
- Bills with no status in the source (7%) are left out of the chance of becoming law.
- The dashboard is updated by hand. The weekly job only checks whether the source changed.

## Author

Fabrício Júnio · [GitHub](https://github.com/fabriciojunio) · [LinkedIn](https://www.linkedin.com/in/fabricio-junio-dias)

Data from the Chamber of Deputies, free to use with attribution. Code under the [MIT](LICENSE) license.
