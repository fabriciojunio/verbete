"""Testes das métricas multirrótulo, contra respostas conhecidas.

O caso que mais importa aqui é o do modelo que não prevê nada. Com 32 temas e
pouco mais de um tema por proposição, ele acerta a esmagadora maioria das
células, e qualquer métrica que não distinga isso de um modelo bom torna o
projeto inútil sem dar erro.
"""

from __future__ import annotations

import numpy as np
import pytest

from verbete.dominio.avaliacao import (
    acerto_exato,
    ao_menos_um_certo,
    avaliar,
    macro,
    melhor_limiar_por_rotulo,
    micro,
    por_rotulo,
    precisao_revocacao_f1,
)

# ------------------------------------------------------- valores fechados


def test_f1_perfeito():
    y = np.array([[1, 0], [0, 1]], dtype=bool)
    m = precisao_revocacao_f1(y, y)
    assert m["f1"] == pytest.approx(1.0)
    assert m["fp"] == 0 and m["fn"] == 0


def test_f1_tem_valor_fechado():
    """2 verdadeiros positivos, 1 falso positivo, 1 falso negativo.

    Precisão 2/3, revocação 2/3, F1 2/3.
    """
    y = np.array([1, 1, 0, 1])
    p = np.array([1, 1, 1, 0])
    m = precisao_revocacao_f1(y, p)
    assert m["precisao"] == pytest.approx(2 / 3)
    assert m["revocacao"] == pytest.approx(2 / 3)
    assert m["f1"] == pytest.approx(2 / 3)


def test_modelo_que_nao_preve_nada_tem_f1_zero():
    """O caso que o projeto mais precisa distinguir.

    Ele acerta quase toda célula da matriz, e acurácia por célula o premiaria.
    F1 o reprova, que é o comportamento certo.
    """
    y = np.zeros((100, 32), dtype=bool)
    y[np.arange(100), np.random.default_rng(0).integers(0, 32, 100)] = True
    p = np.zeros_like(y)
    assert (y == p).mean() > 0.95, "a acurácia por célula premiaria este modelo"
    assert micro(y, p)["f1"] == 0.0
    assert macro(y, p)["f1"] == 0.0


def test_modelo_que_preve_tudo_tem_revocacao_um_e_precisao_baixa():
    y = np.zeros((50, 32), dtype=bool)
    y[:, 0] = True
    p = np.ones_like(y)
    m = micro(y, p)
    assert m["revocacao"] == pytest.approx(1.0)
    assert m["precisao"] == pytest.approx(1 / 32)


# ----------------------------------------------------------- micro e macro


def test_macro_e_micro_coincidem_com_rotulos_equilibrados():
    y = np.array([[1, 0], [0, 1], [1, 0], [0, 1]], dtype=bool)
    p = y.copy()
    assert micro(y, p)["f1"] == pytest.approx(macro(y, p)["f1"])


def test_macro_cai_quando_o_rotulo_raro_e_ignorado():
    """O resultado que a distância entre micro e macro mede.

    Um tema com 98 casos e outro com 2. O modelo acerta o comum e ignora o raro:
    o micro-F1 continua alto e o macro cai pela metade.
    """
    y = np.zeros((100, 2), dtype=bool)
    y[:98, 0] = True
    y[98:, 1] = True
    p = np.zeros_like(y)
    p[:98, 0] = True
    assert micro(y, p)["f1"] > 0.98
    assert macro(y, p)["f1"] == pytest.approx(0.5)


def test_macro_ignora_rotulo_sem_nenhum_caso():
    """F1 de um rótulo que não aparece é indefinido, não zero.

    Contá-lo como zero puniria o modelo por um rótulo que ele não teve chance de
    acertar, e com 32 temas e um recorte pequeno isso acontece sempre.
    """
    y = np.zeros((10, 3), dtype=bool)
    y[:, 0] = True
    p = y.copy()
    m = macro(y, p)
    assert m["rotulos"] == 1
    assert m["f1"] == pytest.approx(1.0)


# ---------------------------------------------------------- acerto por linha


def test_acerto_exato_exige_o_conjunto_inteiro():
    y = np.array([[1, 1, 0], [1, 0, 0]], dtype=bool)
    p = np.array([[1, 1, 0], [1, 1, 0]], dtype=bool)
    assert acerto_exato(y, p) == pytest.approx(0.5)


def test_ao_menos_um_certo_e_mais_brando_que_o_exato():
    y = np.array([[1, 1, 0], [1, 0, 0]], dtype=bool)
    p = np.array([[1, 0, 0], [1, 1, 0]], dtype=bool)
    assert acerto_exato(y, p) == pytest.approx(0.0)
    assert ao_menos_um_certo(y, p) == pytest.approx(1.0)


def test_ao_menos_um_certo_ignora_linha_sem_previsao():
    """Linha em que o modelo não opinou não conta como acerto nem como erro.

    Contar como erro misturaria duas coisas: errar e não responder.
    """
    y = np.array([[1, 0], [1, 0]], dtype=bool)
    p = np.array([[1, 0], [0, 0]], dtype=bool)
    assert ao_menos_um_certo(y, p) == pytest.approx(1.0)


def test_por_rotulo_sai_ordenado_por_apoio():
    y = np.zeros((10, 3), dtype=bool)
    y[:8, 0] = True
    y[:5, 1] = True
    y[:1, 2] = True
    linhas = por_rotulo(y, y, ["a", "b", "c"])
    assert [x["rotulo"] for x in linhas] == ["a", "b", "c"]
    assert [x["apoio"] for x in linhas] == [8, 5, 1]


def test_avaliar_reune_tudo_e_calcula_a_distancia():
    y = np.zeros((100, 2), dtype=bool)
    y[:98, 0] = True
    y[98:, 1] = True
    p = np.zeros_like(y)
    p[:98, 0] = True
    d = avaliar(y, p, nomes=["comum", "raro"])
    assert d["distancia_micro_macro"] == pytest.approx(
        d["micro_f1"] - d["macro_f1"]
    )
    assert d["distancia_micro_macro"] > 0.4
    assert len(d["por_rotulo"]) == 2


# ------------------------------------------------------- limiar por rótulo


def test_limiar_por_rotulo_acha_o_corte_que_separa():
    y = np.array([[1], [1], [0], [0]], dtype=bool)
    s = np.array([[0.9], [0.8], [0.2], [0.1]])
    limiar = melhor_limiar_por_rotulo(y, s)
    assert 0.2 < limiar[0] <= 0.8


def test_limiar_por_rotulo_difere_entre_rotulos_de_frequencia_diferente():
    """E o motivo de existir: um corte só para 32 temas e simplicidade falsa."""
    rng = np.random.default_rng(4)
    n = 600
    y = np.zeros((n, 2), dtype=bool)
    y[: n // 2, 0] = True      # tema comum
    y[: n // 50, 1] = True     # tema raro
    s = np.zeros((n, 2))
    s[:, 0] = np.where(y[:, 0], rng.uniform(0.5, 0.9, n), rng.uniform(0.1, 0.5, n))
    s[:, 1] = np.where(y[:, 1], rng.uniform(0.2, 0.4, n), rng.uniform(0.0, 0.2, n))
    limiares = melhor_limiar_por_rotulo(y, s)
    assert limiares[0] != limiares[1]
    assert limiares[1] < limiares[0], "o tema raro precisa de um corte mais baixo"


def test_limiar_de_rotulo_sem_caso_fica_no_padrao():
    y = np.zeros((10, 2), dtype=bool)
    y[:5, 0] = True
    limiares = melhor_limiar_por_rotulo(y, np.random.default_rng(5).random((10, 2)))
    assert limiares[1] == pytest.approx(0.5)
