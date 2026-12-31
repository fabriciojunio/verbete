"""Quanto o F1 medido poderia variar se o teste fosse outra amostra.

Um F1 de 0,64 sem intervalo não diz se 0,65 é melhor. Aqui a incerteza sai de
reamostragem por proposição: cada rodada sorteia proposições com reposição e
recalcula a métrica. A linha inteira é sorteada, e não a célula, porque os temas
de uma mesma proposição não são independentes entre si.

A comparação entre dois modelos usa as mesmas linhas sorteadas nos dois. Assim a
dificuldade da amostra some da conta e sobra só a diferença entre eles.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Intervalo:
    valor: float
    inferior: float
    superior: float

    def contem(self, x: float) -> bool:
        return self.inferior <= x <= self.superior


def _por_linha(y: np.ndarray, p: np.ndarray) -> np.ndarray:
    """Acertos, alarmes falsos e perdas de cada linha e rótulo: (n, r, 3)."""
    y, p = np.asarray(y, dtype=bool), np.asarray(p, dtype=bool)
    if y.shape != p.shape:
        raise ValueError(f"formatos diferentes: {y.shape} e {p.shape}")
    return np.stack([y & p, ~y & p, y & ~p], axis=2).astype(np.int32)


def _f1(vp, fp, fn):
    base = 2 * vp + fp + fn
    return np.divide(2 * vp, base, out=np.zeros_like(base, dtype=float), where=base > 0)


def _micro_e_macro(somas: np.ndarray) -> tuple[float, float]:
    vp, fp, fn = somas.T
    tem_caso = (vp + fn) > 0
    micro = float(_f1(vp.sum(), fp.sum(), fn.sum()))
    macro = float(_f1(vp, fp, fn)[tem_caso].mean()) if tem_caso.any() else 0.0
    return micro, macro


def _reamostrar(contagens: list[np.ndarray], rodadas: int, semente: int) -> np.ndarray:
    n = contagens[0].shape[0]
    if n == 0:
        raise ValueError("sem linhas para reamostrar")
    rng = np.random.default_rng(semente)
    planas = [c.reshape(n, -1) for c in contagens]
    saida = np.empty((rodadas, len(contagens), 2))
    for i in range(rodadas):
        # Sortear n linhas com reposição é o mesmo que dar a cada linha um peso
        # inteiro. O produto pelo peso evita copiar a matriz a cada rodada.
        peso = np.bincount(rng.integers(0, n, n), minlength=n)
        for j, (c, plana) in enumerate(zip(contagens, planas, strict=True)):
            saida[i, j] = _micro_e_macro((peso @ plana).reshape(c.shape[1:]))
    return saida


def _intervalo(valor: float, amostras: np.ndarray, confianca: float) -> Intervalo:
    cauda = (1 - confianca) / 2
    inferior, superior = np.quantile(amostras, [cauda, 1 - cauda])
    return Intervalo(valor, float(inferior), float(superior))


def intervalo_do_f1(
    y: np.ndarray,
    p: np.ndarray,
    rodadas: int = 1000,
    confianca: float = 0.95,
    semente: int = 20261231,
) -> dict[str, Intervalo]:
    c = _por_linha(y, p)
    micro, macro = _micro_e_macro(c.sum(axis=0))
    amostras = _reamostrar([c], rodadas, semente)[:, 0]
    return {
        "micro_f1": _intervalo(micro, amostras[:, 0], confianca),
        "macro_f1": _intervalo(macro, amostras[:, 1], confianca),
    }


def diferenca_pareada(
    y: np.ndarray,
    novo: np.ndarray,
    atual: np.ndarray,
    rodadas: int = 1000,
    confianca: float = 0.95,
    semente: int = 20261231,
) -> dict[str, Intervalo]:
    """Novo menos atual. Intervalo que não contém zero indica diferença real."""
    cn, ca = _por_linha(y, novo), _por_linha(y, atual)
    vn, va = _micro_e_macro(cn.sum(axis=0)), _micro_e_macro(ca.sum(axis=0))
    amostras = _reamostrar([cn, ca], rodadas, semente)
    d = amostras[:, 0] - amostras[:, 1]
    return {
        nome: _intervalo(vn[k] - va[k], d[:, k], confianca)
        for k, nome in enumerate(("micro_f1", "macro_f1"))
    }
