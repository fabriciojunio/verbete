"""O texto que chega hoje ainda parece com o que treinou o modelo?

O modelo aprende com proposições antigas e classifica as novas. Quando o assunto
da Câmara muda, a qualidade cai antes que alguém tenha rótulo novo para medir.
Estes índices olham só a entrada e a saída, então avisam sem esperar o rótulo.

PSI (índice de estabilidade populacional): soma de (atual - base) * ln(atual/base)
nas faixas. As faixas usuais de leitura são 0,10 e 0,25. Elas são convenção do
mercado de crédito, não teste estatístico; por isso `faixa` devolve um nome e não
um p-valor.
"""

from __future__ import annotations

import numpy as np

PISO = 1e-4
ATENCAO = 0.10
ALERTA = 0.25


def psi(base: np.ndarray, atual: np.ndarray) -> float:
    """PSI entre duas distribuições dadas em contagem ou proporção por faixa."""
    base, atual = np.asarray(base, dtype=float), np.asarray(atual, dtype=float)
    if base.shape != atual.shape or base.ndim != 1:
        raise ValueError("as duas distribuições precisam das mesmas faixas")
    if (base < 0).any() or (atual < 0).any():
        raise ValueError("faixa com valor negativo")
    if base.sum() == 0 or atual.sum() == 0:
        raise ValueError("distribuição vazia")
    # O piso evita divisão por zero em faixa que sumiu. Sem ele, um tema que
    # deixa de aparecer levaria o índice a infinito.
    b = np.maximum(base / base.sum(), PISO)
    a = np.maximum(atual / atual.sum(), PISO)
    return float(((a - b) * np.log(a / b)).sum())


def psi_de_valores(base: np.ndarray, atual: np.ndarray, faixas: int = 10) -> float:
    """PSI de uma variável contínua, com faixas de mesma população na base."""
    base, atual = np.asarray(base, dtype=float), np.asarray(atual, dtype=float)
    cortes = np.unique(np.quantile(base, np.linspace(0, 1, faixas + 1)[1:-1]))
    limites = np.concatenate([[-np.inf], cortes, [np.inf]])
    return psi(np.histogram(base, limites)[0], np.histogram(atual, limites)[0])


def faixa(indice: float) -> str:
    if indice < ATENCAO:
        return "estável"
    return "atenção" if indice < ALERTA else "alerta"


def fora_do_vocabulario(textos: list[str], vocabulario: set[str]) -> float:
    """Parte das palavras novas que o modelo nunca viu no treino."""
    palavras = [p for t in textos for p in t.split() if len(p) > 2]
    if not palavras:
        return 0.0
    return sum(p not in vocabulario for p in palavras) / len(palavras)
