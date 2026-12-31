"""Treina na base completa, com divisão por tempo e comparação honesta.

Divisão: tudo que foi apresentado antes do ano de validação treina, o ano de
validação escolhe os limiares e o ano de teste só mede. O sorteio aleatório
poria no treino a quase-cópia de uma proposição do teste, porque o mesmo projeto
volta a cada legislatura com ementa parecida.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from verbete.aplicacao.classificador import (
    PorPalavraChave,
    SempreOsFrequentes,
    TfidfLinear,
    matriz_de_rotulos,
    montar_texto,
)
from verbete.dominio.avaliacao import avaliar, melhor_limiar_por_rotulo
from verbete.dominio.incerteza import diferenca_pareada, intervalo_do_f1


@dataclass
class Divisao:
    treino: list[dict]
    validacao: list[dict]
    teste: list[dict]

    @classmethod
    def por_ano(cls, registros: list[dict], validacao: int, teste: int) -> Divisao:
        if not validacao < teste:
            raise ValueError("o ano de validação vem antes do ano de teste")
        d = cls(
            [r for r in registros if r["ano"] < validacao],
            [r for r in registros if r["ano"] == validacao],
            [r for r in registros if r["ano"] == teste],
        )
        vazios = [n for n in ("treino", "validacao", "teste") if not getattr(d, n)]
        if vazios:
            raise ValueError(f"divisão sem dados em: {', '.join(vazios)}")
        return d

    def tamanhos(self) -> dict[str, int]:
        return {n: len(getattr(self, n)) for n in ("treino", "validacao", "teste")}


def primeiras_por_ano(registros: list[dict], quantas: int) -> list[dict]:
    """As primeiras de cada ano pelo identificador, como a API as devolvia."""
    vistos: dict[int, int] = {}
    saida = []
    for r in sorted(registros, key=lambda r: (r["ano"], r["id"])):
        vistos[r["ano"]] = vistos.get(r["ano"], 0) + 1
        if vistos[r["ano"]] <= quantas:
            saida.append(r)
    return saida


def textos(registros: list[dict], com_indexacao: bool = False) -> list[str]:
    return [montar_texto(r, usar_keywords=com_indexacao) for r in registros]


def ajustar_com_limiar(
    d: Divisao, temas: list[str], com_indexacao: bool = False
) -> tuple[TfidfLinear, np.ndarray]:
    modelo = TfidfLinear().ajustar(
        textos(d.treino, com_indexacao), matriz_de_rotulos(d.treino, temas)
    )
    limiares = melhor_limiar_por_rotulo(
        matriz_de_rotulos(d.validacao, temas),
        modelo.escores(textos(d.validacao, com_indexacao)),
    )
    return modelo, limiares


def comparar(d: Divisao, temas: list[str], rodadas: int = 1000) -> dict:
    """Mede as duas linhas de base e o modelo no mesmo teste."""
    y = matriz_de_rotulos(d.teste, temas)
    x_treino, y_treino = textos(d.treino), matriz_de_rotulos(d.treino, temas)
    x_teste = textos(d.teste)

    previsoes = {
        "sempre_os_frequentes": SempreOsFrequentes().ajustar(x_treino, y_treino).prever(x_teste),
        "por_palavra_chave": PorPalavraChave(temas=temas).ajustar(x_treino, y_treino).prever(x_teste),
    }
    modelo, limiares = ajustar_com_limiar(d, temas)
    escores = modelo.escores(x_teste)
    previsoes["tfidf_linear"] = escores >= limiares

    def _em_numeros(intervalos):
        return {
            k: {"valor": i.valor, "de": i.inferior, "ate": i.superior}
            for k, i in intervalos.items()
        }

    return {
        "modelo": modelo,
        "limiares": limiares,
        "escores": escores,
        "y": y,
        "previsoes": previsoes,
        "metricas": {
            nome: {
                **avaliar(y, p, nomes=temas),
                "intervalo": _em_numeros(intervalo_do_f1(y, p, rodadas)),
            }
            for nome, p in previsoes.items()
        },
        "ganho_sobre_palavra_chave": _em_numeros(
            diferenca_pareada(
                y, previsoes["tfidf_linear"], previsoes["por_palavra_chave"], rodadas
            )
        ),
    }
