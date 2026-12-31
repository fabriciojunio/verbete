"""Métricas para classificação com vários temas por proposição.

Acurácia não serve aqui. São 32 temas e cerca de 2,5 por proposição, então quem
responde "nenhum tema" acerta mais de 90% das células e é inútil. Valem as
métricas que olham o tema marcado:

    micro-F1    soma acertos e erros de todos os temas; os comuns mandam
    macro-F1    média do F1 de cada tema; o raro pesa igual ao comum

As duas aparecem sempre juntas. A distância entre elas mostra o quanto o modelo
funciona só nos temas comuns.
"""

from __future__ import annotations

import numpy as np


def _binario(y) -> np.ndarray:
    return np.asarray(y).astype(bool)


def contagens(y: np.ndarray, p: np.ndarray) -> tuple[int, int, int]:
    y, p = _binario(y), _binario(p)
    vp = int((y & p).sum())
    fp = int((~y & p).sum())
    fn = int((y & ~p).sum())
    return vp, fp, fn


def precisao_revocacao_f1(y: np.ndarray, p: np.ndarray) -> dict:
    vp, fp, fn = contagens(y, p)
    precisao = vp / (vp + fp) if vp + fp else 0.0
    revocacao = vp / (vp + fn) if vp + fn else 0.0
    f1 = (
        2 * precisao * revocacao / (precisao + revocacao)
        if precisao + revocacao
        else 0.0
    )
    return {
        "precisao": precisao,
        "revocacao": revocacao,
        "f1": f1,
        "vp": vp,
        "fp": fp,
        "fn": fn,
    }


def micro(y: np.ndarray, p: np.ndarray) -> dict:
    """Soma todas as células antes de calcular. O tema frequente manda."""
    return precisao_revocacao_f1(np.asarray(y).ravel(), np.asarray(p).ravel())


def macro(y: np.ndarray, p: np.ndarray) -> dict:
    """Média por tema. Um tema raro pesa o mesmo que um comum.

    Tema sem nenhum caso no conjunto fica fora da média. O F1 dele não é zero, é
    indefinido, e contar como zero puniria o modelo por algo que ele não teve
    chance de acertar.
    """
    y = np.asarray(y)
    p = np.asarray(p)
    por_rotulo = []
    for j in range(y.shape[1]):
        if not y[:, j].any():
            continue
        por_rotulo.append(precisao_revocacao_f1(y[:, j], p[:, j]))
    if not por_rotulo:
        return {"precisao": 0.0, "revocacao": 0.0, "f1": 0.0, "rotulos": 0}
    return {
        "precisao": float(np.mean([x["precisao"] for x in por_rotulo])),
        "revocacao": float(np.mean([x["revocacao"] for x in por_rotulo])),
        "f1": float(np.mean([x["f1"] for x in por_rotulo])),
        "rotulos": len(por_rotulo),
    }


def por_rotulo(
    y: np.ndarray, p: np.ndarray, nomes: list[str]
) -> list[dict]:
    y = np.asarray(y)
    p = np.asarray(p)
    saida = []
    for j, nome in enumerate(nomes):
        m = precisao_revocacao_f1(y[:, j], p[:, j])
        saida.append(
            {
                "rotulo": nome,
                "apoio": int(y[:, j].sum()),
                "previstos": int(p[:, j].sum()),
                **m,
            }
        )
    return sorted(saida, key=lambda d: -d["apoio"])


def acerto_exato(y: np.ndarray, p: np.ndarray) -> float:
    """Fração de proposições com o conjunto de temas exatamente igual."""
    y = np.asarray(y)
    p = np.asarray(p)
    return float((y.astype(bool) == p.astype(bool)).all(axis=1).mean())


def ao_menos_um_certo(y: np.ndarray, p: np.ndarray) -> float:
    """Fração com ao menos um tema certo, entre as que receberam algum tema.

    Acertar um dos dois temas já leva a proposição para a mesa certa.
    """
    y = _binario(y)
    p = _binario(p)
    tem_previsao = p.any(axis=1)
    if not tem_previsao.any():
        return 0.0
    return float((y & p).any(axis=1)[tem_previsao].mean())


def avaliar(y: np.ndarray, p: np.ndarray, nomes: list[str] | None = None) -> dict:
    y = np.asarray(y)
    p = np.asarray(p)
    d = {
        "n": int(y.shape[0]),
        "rotulos": int(y.shape[1]),
        "micro_f1": micro(y, p)["f1"],
        "macro_f1": macro(y, p)["f1"],
        "micro_precisao": micro(y, p)["precisao"],
        "micro_revocacao": micro(y, p)["revocacao"],
        "acerto_exato": acerto_exato(y, p),
        "ao_menos_um_certo": ao_menos_um_certo(y, p),
        "temas_previstos_por_linha": float(np.asarray(p).sum(axis=1).mean()),
        "temas_certos_por_linha": float(np.asarray(y).sum(axis=1).mean()),
    }
    d["distancia_micro_macro"] = d["micro_f1"] - d["macro_f1"]
    if nomes is not None:
        d["por_rotulo"] = por_rotulo(y, p, nomes)
    return d


def melhor_limiar_por_rotulo(
    y: np.ndarray,
    escores: np.ndarray,
    candidatos: np.ndarray | None = None,
) -> np.ndarray:
    """Um limiar por tema, o que dá o maior F1 naquele tema.

    O corte que serve para um tema com 900 casos nunca dispara para um com 12. A
    escolha é feita na validação, nunca no teste, e os limiares são gravados
    junto do modelo, porque fazem parte dele.
    """
    y = np.asarray(y)
    escores = np.asarray(escores, dtype=float)
    if candidatos is None:
        candidatos = np.linspace(0.05, 0.95, 19)
    limiares = np.full(y.shape[1], 0.5)
    for j in range(y.shape[1]):
        if not y[:, j].any():
            continue
        melhor, melhor_f1 = 0.5, -1.0
        for c in candidatos:
            f1 = precisao_revocacao_f1(y[:, j], escores[:, j] >= c)["f1"]
            if f1 > melhor_f1:
                melhor, melhor_f1 = float(c), f1
        limiares[j] = melhor
    return limiares
