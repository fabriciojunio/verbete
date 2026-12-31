"""Treina na base inteira e mede seis perguntas.

    ano a ano        o modelo de cada ano, treinado só com o passado dele, se
                     mantém? Um único ano de teste pode ter sido sorte
    amostra antiga   a primeira versão usou as 1.500 primeiras proposições de
                     cada ano. Quanto isso custou, no mesmo teste?
    mais dado ajuda? curva de aprendizado com frações crescentes do treino
    indexação        quanto o F1 sobe quando as palavras-chave da Câmara entram.
                     Elas são escritas por quem define o tema, então esse ganho
                     é vazamento e não vale em produção

    lotes            tirando do teste os dias em que um gabinete apresentou
                     dezenas de propostas de uma vez, a nota muda?
    abstenção        respondendo só os casos em que o modelo está mais seguro,
                     quanto o F1 sobe?

Uso:
    python experimentos/base_completa.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from verbete.adaptadores.base import Base
from verbete.aplicacao.classificador import matriz_de_rotulos
from verbete.aplicacao.treino import (
    Divisao,
    ajustar_com_limiar,
    comparar,
    primeiras_por_ano,
    textos,
)
from verbete.dominio.avaliacao import micro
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


def amostra_antiga(completa: Divisao, temas, completo, rodadas) -> dict:
    """Mesma divisão e mesmo teste; muda só o que entrou no treino.

    O teste é o próprio objeto da divisão completa. Montar outro, com as mesmas
    linhas em outra ordem, compararia a previsão de uma proposição com o rótulo
    de outra, e o número sairia errado sem nenhum aviso.
    """
    d = Divisao(
        primeiras_por_ano(completa.treino, POR_ANO_NA_AMOSTRA_ANTIGA),
        primeiras_por_ano(completa.validacao, POR_ANO_NA_AMOSTRA_ANTIGA),
        completa.teste,
    )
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


def sem_lotes(r: dict, teste: list[dict], em_lote: set[int], rodadas: int) -> dict:
    """A nota do mesmo modelo sem as propostas apresentadas em lote."""
    fica = np.array([p["id"] not in em_lote for p in teste])
    p = r["previsoes"]["tfidf_linear"]
    return {
        "fora": int((~fica).sum()),
        "restam": int(fica.sum()),
        **_numeros(intervalo_do_f1(r["y"][fica], p[fica], rodadas)),
        "so_lotes_micro_f1": round(micro(r["y"][~fica], p[~fica])["f1"], 4),
    }


def abstencao(r: dict) -> list[dict]:
    """Segurança é a folga do melhor tema sobre o limiar dele, e não o escore puro.

    Cada tema tem o próprio limiar. Um escore de 0,6 é muita folga num tema com
    limiar 0,3 e nenhuma num tema com limiar 0,6.
    """
    folga = (r["escores"] - r["limiares"]).max(axis=1)
    p = r["previsoes"]["tfidf_linear"]
    saida = []
    for cobertura in (1.0, 0.9, 0.8, 0.7, 0.5, 0.3):
        fica = folga >= np.quantile(folga, 1 - cobertura)
        saida.append(
            {
                "cobertura": round(float(fica.mean()), 3),
                "micro_f1": round(micro(r["y"][fica], p[fica])["f1"], 4),
            }
        )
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
    antiga = amostra_antiga(d, temas, completo, args.rodadas)
    ganho = antiga["ganho_da_base_completa"]["micro_f1"]["valor"]
    direto = r["metricas"]["tfidf_linear"]["micro_f1"] - antiga["metricas"]["micro_f1"]["valor"]
    if abs(ganho - direto) > 1e-3:
        raise RuntimeError(f"ganho pareado {ganho} difere da subtração {direto}")
    print(f"  {antiga['ganho_da_base_completa']}")
    print("== curva de aprendizado ==")
    curva = curva_de_aprendizado(d, temas, args.rodadas)
    print("== vazamento da indexação ==")
    vazamento = _numeros(
        diferenca_pareada(r["y"], _prever(d, temas, com_indexacao=True), completo, args.rodadas)
    )
    print(f"  {vazamento}")

    print("== sem lotes ==")
    lotes = sem_lotes(r, d.teste, base.ids_em_lote(), args.rodadas)
    print(f"  {lotes}")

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
                "sem_lotes": lotes,
                "abstencao": abstencao(r),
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
