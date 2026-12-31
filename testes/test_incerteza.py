import numpy as np
import pytest

from verbete.dominio.avaliacao import macro, micro
from verbete.dominio.incerteza import diferenca_pareada, intervalo_do_f1


@pytest.fixture
def caso():
    rng = np.random.default_rng(7)
    y = rng.random((400, 6)) < 0.25
    erro = rng.random(y.shape) < 0.12
    return y, y ^ erro


def test_valor_central_e_o_mesmo_da_metrica_do_projeto(caso):
    y, p = caso
    r = intervalo_do_f1(y, p, rodadas=50)
    assert r["micro_f1"].valor == pytest.approx(micro(y, p)["f1"])
    assert r["macro_f1"].valor == pytest.approx(macro(y, p)["f1"])


def test_intervalo_cerca_o_valor(caso):
    r = intervalo_do_f1(*caso, rodadas=300)
    for i in r.values():
        assert i.inferior < i.valor < i.superior


def test_mais_linhas_estreitam_o_intervalo(caso):
    y, p = caso
    pequeno = intervalo_do_f1(y[:80], p[:80], rodadas=300)["micro_f1"]
    grande = intervalo_do_f1(y, p, rodadas=300)["micro_f1"]
    assert grande.superior - grande.inferior < pequeno.superior - pequeno.inferior


def test_cobertura_do_intervalo_de_95():
    """Em 200 amostras de uma população conhecida, cerca de 95% cercam a verdade."""
    rng = np.random.default_rng(3)
    y = rng.random((40_000, 3)) < 0.3
    p = y ^ (rng.random(y.shape) < 0.15)
    verdade = micro(y, p)["f1"]
    acertos = 0
    for s in range(200):
        i = rng.integers(0, len(y), 300)
        acertos += intervalo_do_f1(y[i], p[i], rodadas=200, semente=s)[
            "micro_f1"
        ].contem(verdade)
    assert 0.90 <= acertos / 200 <= 0.99


def test_modelo_igual_tem_diferenca_zero(caso):
    y, p = caso
    r = diferenca_pareada(y, p, p, rodadas=100)
    assert r["micro_f1"].valor == 0
    assert r["micro_f1"].contem(0)


def test_diferenca_clara_nao_contem_zero(caso):
    y, p = caso
    pior = p ^ (np.random.default_rng(1).random(p.shape) < 0.2)
    r = diferenca_pareada(y, p, pior, rodadas=200)
    assert r["micro_f1"].inferior > 0


def test_rotulo_sem_caso_fica_fora_do_macro():
    y = np.zeros((50, 2), dtype=bool)
    y[:20, 0] = True
    r = intervalo_do_f1(y, y, rodadas=50)
    assert r["macro_f1"].valor == 1


def test_mesma_semente_mesmo_resultado(caso):
    assert intervalo_do_f1(*caso, rodadas=50) == intervalo_do_f1(*caso, rodadas=50)


def test_recusa_formato_diferente_e_amostra_vazia():
    with pytest.raises(ValueError, match="formatos"):
        intervalo_do_f1(np.zeros((3, 2)), np.zeros((3, 3)))
    with pytest.raises(ValueError, match="sem linhas"):
        intervalo_do_f1(np.zeros((0, 2)), np.zeros((0, 2)))
