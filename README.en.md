# Verbete

*[Leia em português](README.md)*

Classifies **Brazilian bills by topic**, from their official summary, using the
official 32-topic taxonomy of the Chamber of Deputies. It is the engine of a
regulatory monitoring product: knowing, on the day a bill is introduced, which
clients it affects.

**The numbers, live:** [https://fabriciojunio.vercel.app/resultados/verbete](https://fabriciojunio.vercel.app/resultados/verbete) · the abstention curve, with coverage on one side and F1 on the other, without running anything.

```
python experimentos/01_coletar.py --anos 2022 2023 2024 --maximo-por-ano 1500
python experimentos/02_treinar.py --ano-de-teste 2024
python experimentos/03_abstencao_e_explicacao.py
python experimentos/04_figuras.py
python -m pytest testes/ -q          # 41 tests
```

## In one paragraph

4,500 bills from 2022 to 2024, each with the topics assigned by the Chamber's own
indexing. 99.9% have at least one topic. The problem is multi-label, the taxonomy is
uneven (the most common topic has 1,207 cases, the rarest has 14), and the product
question is not "what is the F1" but **"at what coverage can I get what F1"**, because
a wrong classification costs more than giving no opinion.

## The main result: the size of the annotation leak

The `keywords` field of the API is filled in **by the same human indexing that assigns
the topic**, at the same moment. Using it as a feature means using part of the work
that produced the label. The project trains the same model with and without it:

| | micro-F1 | macro-F1 |
|---|---|---|
| without the keywords (**what exists in production**) | **0.542** | **0.473** |
| with the indexing keywords | 0.682 | 0.596 |
| difference | **+0.140** | **+0.123** |

A model using the keywords would look **26% better** than it will be on the day a bill
arrives with no indexing at all. This number does not show up on its own: it only
exists because someone asked where the feature comes from.

![the size of the leak](resultados/figuras/vazamento.png)

## How much the model gains over having no model

| model | micro-F1 | macro-F1 | exact match | at least one right |
|---|---|---|---|---|
| always the most frequent topics | 0.212 | 0.023 | 0.033 | 0.354 |
| rule based on words in the topic name | 0.294 | 0.263 | 0.075 | 0.675 |
| **TF-IDF with one logistic regression per topic** | **0.542** | **0.473** | 0.199 | 0.853 |

A **2.56x** gain over not reading the text and **1.84x** over the dictionary rule. The
dictionary rule is not a straw man: it is what someone builds in an afternoon, and on
its own it already gets one of the topics right in two thirds of the cases.

**The distance between micro and macro is the result**, not a detail: 0.069. It
measures how much the model works only on common topics. Reporting micro-F1 alone would
hide that the taxonomy is not fully covered.

## When the model should stay silent

In a monitoring product, a wrong topic sends the document to the wrong desk, and that
is only found out late. The product question is the coverage curve:

| confidence threshold | coverage | micro-F1 | macro-F1 |
|---|---|---|---|
| 0.358 | 99.9% | 0.542 | 0.473 |
| 0.636 | 80.0% | 0.604 | 0.534 |
| 0.835 | 50.0% | 0.653 | 0.591 |
| 0.972 | 10.0% | 0.694 | 0.610 |

**The honest answer is that it cannot be done.** The 0.70 micro-F1 target is not reached
at any coverage: the best point on the curve is 0.694, answering 10% of the cases. With
this model, tightening the confidence threshold does not buy enough quality, and the way
forward is to improve the model, not the threshold.

Maximum gain from abstaining: **+0.152** micro-F1, at the cost of 90% of the throughput.

## The explanation comes from the model that decides

The classifier is linear on purpose. In a regulated sector someone will ask why the bill
went to the tax desk, and with a linear model the answer is the coefficients of the
classifier **itself**, not a later approximation. An explanation that does not come from
the model that decided is a second opinion.

The terms below stay in Portuguese, because that is the language of the bills.

**Where it gets it right, and what weighs in:**

| topic | F1 | cases | terms with the highest weight |
|---|---|---|---|
| Tributes and Commemorative Dates | 0.85 | 93 | dia, nacional, denomina, declara |
| Roads, Transport and Mobility | 0.83 | 135 | transporte, trânsito, veículos, passageiros |
| Criminal Law and Procedure | 0.77 | 206 | penal, crimes, decreto, crime |
| Education | 0.76 | 136 | educação, ensino, escolas, escolar |
| Health | 0.70 | 255 | saúde, medicamentos, doenças, tratamento |

**Where it gets it wrong, and why:**

| topic | F1 | cases | reading |
|---|---|---|---|
| Constitutional Law | 0.01 | 7 | seven cases in the test set: there is nothing to learn from |
| International Relations | 0.17 | 12 | same, and the terms it picked up are generic |
| Law and Justice | 0.25 | 46 | umbrella topic, overlaps with almost all the others |
| Sports and Leisure | 0.26 | 36 | the terms are right (atletas, futebol), volume is missing |

The pattern is clear and works as a diagnosis: **the model works where there are
examples**, which is exactly what macro-F1 charges for and micro-F1 hides.

![F1 by topic](resultados/figuras/por_tema.png)

## The decisions that change the number

- **temporal split, not random.** Bills on the same subject come back in every
  legislature with almost the same summary. With a random split, the near-copy from 2023
  lands in training and the other one in test, and the model seems to understand text when
  it is recognizing text it has already seen. Training on 2022 and 2023, testing on 2024,
  which is also the real use: train on the past and run on what arrives tomorrow;
- **one threshold per topic, tuned on validation.** A single threshold for 32 topics with
  very different frequencies is false simplicity: the cut that suits a topic with 900 cases
  never fires for one with 12;
- **`class_weight="balanced"`.** Without it the rare topics never fire, macro-F1 collapses
  and micro-F1 still looks good;
- **a label with no cases in the set is left out of the macro average.** The F1 of a label
  that does not appear is undefined, not zero, and counting it as zero would punish the
  model for a label it had no chance to get right;
- **accents removed during normalization.** A decision with a cost: "público" and "publico"
  become the same thing, which helps, but different words also collide. It is worth it here
  because the summaries are written by many hands and accents vary, and a term written both
  ways would become two terms with half the frequency each.

## Why not a transformer

It would probably win. It is not here because the project had no honest way to measure the
gain without a GPU and without time for tuning, and a number from a poorly tuned model is
worse than no number. The limit is stated instead of disguised, and the path is open: the
candidates share the same interface, and adding a fourth model changes nothing in the rest
of the project.

## What this project is not

- **it is not a finished product.** With a micro-F1 of 0.542 it helps prioritize a queue for
  human reading, not replace it;
- **it does not work for another taxonomy.** The 32 topics belong to the Chamber, and the list
  came from the API, it was not made up here;
- **it does not read the full text.** The API provides the PDF link, and using it would change
  the problem: more text, more cost and probably more F1. The scope is the summary on purpose,
  because that is what exists the minute a bill is introduced.

## Structure

```
verbete/dominio/      evaluation (multi-label, abstention, threshold per label)
verbete/aplicacao/    classifier (the three candidates and the normalization)
verbete/adaptadores/  Chamber (open data API, with pagination and failures)
experimentos/         01 collect, 02 train, 03 abstention, 04 figures
testes/               41 tests
```

No test calls the API. What is checked is the metric and model logic, with a synthetic corpus
whose answer is known, because a test that depends on an external service breaks continuous
integration for reasons unrelated to the code.

## Source

Open data from the Brazilian Chamber of Deputies,
`https://dadosabertos.camara.leg.br/api/v2`. No key, no sign-up. The topic taxonomy comes from
`/referencias/proposicoes/codTema`, and the downloaded slice is in
`resultados/cartao_do_dado.json` with date and count.

## References

- Tsoumakas, G.; Katakis, I. (2007). *Multi-label classification: an overview*
- Benjamini, Y.; Hochberg, Y. (1995). *Controlling the false discovery rate*
- Peduzzi, P. et al. (1996). *A simulation study of the number of events per
  variable in logistic regression analysis*
- Chamber of Deputies, Table of Bill Topics (in Portuguese)
