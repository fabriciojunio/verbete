"""Compara o que chegou agora com o que treinou o modelo, sem precisar de rótulo.

O rótulo oficial de uma proposição leva dias para sair. Até lá, três sinais dizem
se o modelo ainda está em terreno conhecido: palavras que ele nunca viu, mudança
nos temas que ele indica e mudança na confiança dele.
"""

from __future__ import annotations

import numpy as np

from verbete.adaptadores.modelo_em_disco import ModeloPronto
from verbete.aplicacao.classificador import VAZIAS
from verbete.aplicacao.treino import textos
from verbete.dominio.deriva import faixa, fora_do_vocabulario, psi, psi_de_valores

MINIMO = 200


def comparar_periodos(modelo: ModeloPronto, base: list[dict], atual: list[dict]) -> dict:
    if min(len(base), len(atual)) < MINIMO:
        raise ValueError(f"cada período precisa de {MINIMO} proposições")
    tb, ta = textos(base), textos(atual)
    (eb, pb), (ea, pa) = modelo.decidir(tb), modelo.decidir(ta)
    # As palavras vazias saem do vocabulário de propósito; não são novidade.
    palavras = {t for t in modelo.vocabulario if " " not in t} | VAZIAS
    # Soma 1 em cada tema: tema raro que zera num mês não pode, sozinho,
    # disparar o alerta do conjunto inteiro.
    temas = psi(pb.sum(axis=0) + 1, pa.sum(axis=0) + 1)
    confianca = psi_de_valores(eb.max(axis=1), ea.max(axis=1))
    return {
        "proposicoes": {"base": len(base), "atual": len(atual)},
        "psi_dos_temas": {"valor": round(temas, 4), "faixa": faixa(temas)},
        "psi_da_confianca": {"valor": round(confianca, 4), "faixa": faixa(confianca)},
        "palavras_novas": {
            "base": round(fora_do_vocabulario(tb, palavras), 4),
            "atual": round(fora_do_vocabulario(ta, palavras), 4),
        },
        "sem_resposta": {
            "base": round(float(np.mean(~pb.any(axis=1))), 4),
            "atual": round(float(np.mean(~pa.any(axis=1))), 4),
        },
    }


def precisa_de_atencao(relatorio: dict) -> bool:
    return "alerta" in (
        relatorio["psi_dos_temas"]["faixa"],
        relatorio["psi_da_confianca"]["faixa"],
    )
