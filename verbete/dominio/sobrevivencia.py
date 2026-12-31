"""Quanto tempo um projeto leva para ter fim, contando os que ainda não tiveram.

A média de dias dos projetos encerrados subestima o tempo: os lentos ainda estão
abertos e ficam fora da conta. O estimador de Kaplan-Meier usa os abertos como
informação parcial ("até o dia 900 não tinha acabado") em vez de descartá-los.

A comparação entre grupos usa o teste de log-rank, que soma, em cada dia com
evento, a diferença entre o observado e o esperado se os grupos fossem iguais.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

Z_95 = 1.959963984540054


@dataclass(frozen=True)
class Curva:
    dias: np.ndarray
    sobrevivencia: np.ndarray
    inferior: np.ndarray
    superior: np.ndarray
    em_risco: np.ndarray

    def em(self, dia: float) -> float:
        """Parte que segue sem o evento no dia pedido."""
        i = np.searchsorted(self.dias, dia, side="right") - 1
        return 1.0 if i < 0 else float(self.sobrevivencia[i])

    def mediana(self) -> float | None:
        """Dia em que metade já teve o evento. None se isso ainda não ocorreu."""
        abaixo = np.flatnonzero(self.sobrevivencia <= 0.5)
        return float(self.dias[abaixo[0]]) if len(abaixo) else None


def _validar(dias, evento) -> tuple[np.ndarray, np.ndarray]:
    dias, evento = np.asarray(dias, dtype=float), np.asarray(evento, dtype=bool)
    if dias.shape != evento.shape or dias.ndim != 1:
        raise ValueError("dias e evento precisam do mesmo tamanho")
    if len(dias) == 0:
        raise ValueError("sem observações")
    if (dias < 0).any() or not np.isfinite(dias).all():
        raise ValueError("tempo negativo ou ausente")
    return dias, evento


def kaplan_meier(dias, evento) -> Curva:
    dias, evento = _validar(dias, evento)
    tempos, eventos = np.unique(dias[evento], return_counts=True)
    ordenados = np.sort(dias)
    risco = len(dias) - np.searchsorted(ordenados, tempos, side="left")
    s = np.cumprod(1 - eventos / risco)
    # Variância de Greenwood. O intervalo sai em escala log(-log), que nunca
    # passa de 0 ou de 1 como o intervalo simples passaria nas pontas.
    resto = risco - eventos
    with np.errstate(divide="ignore", invalid="ignore"):
        soma = np.cumsum(np.where(resto > 0, eventos / (risco * resto), np.nan))
        erro = np.sqrt(soma) / np.abs(np.log(s))
        baixo = s ** np.exp(Z_95 * erro)
        alto = s ** np.exp(-Z_95 * erro)
    return Curva(
        tempos,
        s,
        np.where(np.isfinite(baixo), baixo, s),
        np.where(np.isfinite(alto), alto, s),
        risco,
    )


def log_rank(dias_a, evento_a, dias_b, evento_b) -> tuple[float, float]:
    """Estatística qui-quadrado de 1 grau e o p-valor."""
    from scipy.stats import chi2

    da, ea = _validar(dias_a, evento_a)
    db, eb = _validar(dias_b, evento_b)
    tempos = np.unique(np.concatenate([da[ea], db[eb]]))
    if len(tempos) == 0:
        raise ValueError("nenhum evento para comparar")

    def _em_cada_tempo(d, e):
        risco = len(d) - np.searchsorted(np.sort(d), tempos, side="left")
        com_evento = np.sort(d[e])
        eventos = np.searchsorted(com_evento, tempos, side="right") - np.searchsorted(
            com_evento, tempos, side="left"
        )
        return risco, eventos

    ra, oa = _em_cada_tempo(da, ea)
    rb, ob = _em_cada_tempo(db, eb)
    r, o = ra + rb, oa + ob
    esperado = o * ra / r
    divisor = np.where(r > 1, r - 1, 1)
    variancia = np.where(r > 1, o * (ra / r) * (rb / r) * (r - o) / divisor, 0)
    if variancia.sum() == 0:
        return 0.0, 1.0
    z2 = float((oa.sum() - esperado.sum()) ** 2 / variancia.sum())
    return z2, float(chi2.sf(z2, 1))
