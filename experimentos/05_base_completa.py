"""Experimento 5: treina na base inteira e mede quatro perguntas.

    ano a ano        o modelo de cada ano, treinado só com o passado dele, se
                     mantém? Um único ano de teste pode ter sido sorte
    amostra antiga   a primeira versão usou as 1.500 primeiras proposições de
                     cada ano. Quanto isso custou, no mesmo teste?
    mais dado ajuda? curva de aprendizado com frações crescentes do treino
    indexação        quanto o F1 sobe quando as palavras-chave da Câmara entram.
                     Elas são escritas por quem define o tema, então esse ganho
                     é vazamento e não vale em produção

Uso:
    python experimentos/05_base_completa.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from verbete.adaptadores.base import Base
from verbete.aplicacao.classificador import matriz_de_rotulos
from verbete.aplicacao.treino import Divisao, ajustar_com_limiar, comparar, textos
from verbete.dominio.incerteza import diferenca_pareada, intervalo_do_f1

ANOS = range(2019, 2027)
TESTE = 2025
POR_ANO_NA_AMOSTRA_ANTIGA = 1500


def _numeros(intervalos) -> dict:
    return {
        k: {"valor": round(i.valor, 4), "de": round(i.inferior, 4), "ate": round(i.superior, 4)}
        for k, i in intervalos.items()
    }


def _prever(d: Divisao, temas, com_indexacao=False):
    modelo, limiares = ajustar_com_limiar(d, temas, com_indexacao)
    return modelo.escores(textos(d.teste, com_indexacao)) >= limiares


def ano_a_ano(corpus, temas, rodadas) -> list[dict]:
    saida = []
    for teste in range(2021, 2027):
        d = Divisao.por_ano(corpus, teste - 1, teste)
        y = matriz_de_rotulos(d.teste, temas)
        medida = _numeros(intervalo_do_f1(y, _prever(d, temas), rodadas))
        saida.append({"ano": teste, **d.tamanhos(), **medida})
        print(f"  {teste}: micro {medida['micro_f1']}, macro {medida['macro_f1']}")
    return saida


def amostra_antiga(corpus, temas, completo, rodadas) -> dict:
    """Mesma divisão e mesmo teste; muda só o que entrou no treino."""
    recorte, vistos = [], {}
    for r in sorted(corpus, key=lambda r: (r["ano"], r["id"])):
        if r["ano"] < TESTE:
            vistos[r["ano"]] = vistos.get(r["ano"], 0) + 1
            if vistos[r["ano"]] > POR_ANO_NA_AMOSTRA_ANTIGA:
                continue
        recorte.append(r)
    d = Divisao.por_ano(recorte, TESTE - 1, TESTE)
    y = matriz_de_rotulos(d.teste, temas)
    antigo = _prever(d, temas)
    ultimo_dia = max(r["apresentada_em"] for r in d.validacao)
    return {
        **d.tamanhos(),
        "ultimo_dia_visto_no_ano_de_validacao": f"{ultimo_dia:%Y-%m-%d}",
        "metricas": _numeros(intervalo_do_f1(y, antigo, rodadas)),
        "ganho_da_base_completa": _numeros(diferenca_pareada(y, completo, antigo, rodadas)),
    }


def curva_de_aprendizado(d: Divisao, temas, rodadas) -> list[dict]:
    ordem = np.random.default_rng(20261231).permutation(len(d.treino))
    y = matriz_de_rotulos(d.teste, temas)
    saida = []
    for fracao in (0.05, 0.1, 0.25, 0.5, 1.0):
        parte = [d.treino[i] for i in ordem[: int(len(ordem) * fracao)]]
        p = _prever(Divisao(parte, d.validacao, d.teste), temas)
        saida.append(
            {"fracao": fracao, "treino": len(parte), **_numeros(intervalo_do_f1(y, p, rodadas))}
        )
        print(f"  {len(parte)} no treino: {saida[-1]['micro_f1']}")
    return saida


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=Path, default=Path("dados/verbete.duckdb"))
    ap.add_argument("--saida", type=Path, default=Path("resultados/base_completa.json"))
    ap.add_argument("--rodadas", type=int, default=1000)
    args = ap.parse_args()

    base = Base(args.base)
    temas, corpus = base.temas(), base.corpus(ANOS)
    d = Divisao.por_ano(corpus, TESTE - 1, TESTE)
    print(f"{len(corpus)} proposições com tema; {d.tamanhos()}")

    print("== modelo principal ==")
    r = comparar(d, temas, args.rodadas)
    completo = r["previsoes"]["tfidf_linear"]

    print("== ano a ano ==")
    anos = ano_a_ano(corpus, temas, args.rodadas)
    print("== amostra antiga ==")
    antiga = amostra_antiga(corpus, temas, completo, args.rodadas)
    print(f"  {antiga['ganho_da_base_completa']}")
    print("== curva de aprendizado ==")
    curva = curva_de_aprendizado(d, temas, args.rodadas)
    print("== vazamento da indexação ==")
    vazamento = _numeros(
        diferenca_pareada(r["y"], _prever(d, temas, com_indexacao=True), completo, args.rodadas)
    )
    print(f"  {vazamento}")

    args.saida.write_text(
        json.dumps(
            {
                "ano_de_teste": TESTE,
                "divisao": d.tamanhos(),
                "metricas": r["metricas"],
                "ganho_sobre_palavra_chave": r["ganho_sobre_palavra_chave"],
                "ano_a_ano": anos,
                "amostra_antiga": antiga,
                "curva_de_aprendizado": curva,
                "vazamento_da_indexacao": vazamento,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"gravado em {args.saida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
