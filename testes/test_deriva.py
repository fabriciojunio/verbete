import numpy as np
import pytest

from verbete.dominio.deriva import faixa, fora_do_vocabulario, psi, psi_de_valores


def test_distribuicao_igual_da_zero():
    assert psi([10, 20, 70], [1, 2, 7]) == pytest.approx(0)


def test_valor_conferido_a_mao():
    # (0,6-0,5)ln(0,6/0,5) + (0,4-0,5)ln(0,4/0,5)
    esperado = 0.1 * np.log(1.2) - 0.1 * np.log(0.8)
    assert psi([50, 50], [60, 40]) == pytest.approx(esperado)


def test_e_simetrico():
    assert psi([50, 50], [80, 20]) == pytest.approx(psi([80, 20], [50, 50]))


def test_faixa_que_some_nao_vira_infinito():
    r = psi([50, 50], [100, 0])
    assert np.isfinite(r)
    assert faixa(r) == "alerta"


def test_valores_da_mesma_origem_ficam_estaveis():
    rng = np.random.default_rng(5)
    assert faixa(psi_de_valores(rng.normal(size=5000), rng.normal(size=5000))) == "estável"


def test_media_deslocada_dispara_alerta():
    rng = np.random.default_rng(5)
    assert faixa(psi_de_valores(rng.normal(size=5000), rng.normal(1, 1, 5000))) == "alerta"


@pytest.mark.parametrize(
    ("indice", "nome"),
    [(0, "estável"), (0.0999, "estável"), (0.10, "atenção"), (0.2499, "atenção"), (0.25, "alerta")],
)
def test_limites_das_faixas(indice, nome):
    assert faixa(indice) == nome


@pytest.mark.parametrize(
    ("base", "atual"), [([1, 2], [1, 2, 3]), ([0, 0], [1, 1]), ([1, -1], [1, 1])]
)
def test_recusa_entrada_invalida(base, atual):
    with pytest.raises(ValueError):
        psi(base, atual)


def test_fora_do_vocabulario():
    assert fora_do_vocabulario(["saude publica drones"], {"saude", "publica"}) == pytest.approx(
        1 / 3
    )
    assert fora_do_vocabulario(["", "a de"], {"saude"}) == 0
