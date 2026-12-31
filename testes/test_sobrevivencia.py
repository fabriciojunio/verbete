import numpy as np
import pytest

from verbete.dominio.sobrevivencia import incidencia_acumulada, kaplan_meier, log_rank


def test_exemplo_conferido_a_mao():
    # 5 casos: eventos nos dias 1, 3 e 4; dias 2 e 5 ainda abertos.
    c = kaplan_meier([1, 2, 3, 4, 5], [1, 0, 1, 1, 0])
    assert c.dias.tolist() == [1, 3, 4]
    assert c.em_risco.tolist() == [5, 3, 2]
    assert c.sobrevivencia == pytest.approx([4 / 5, 4 / 5 * 2 / 3, 4 / 5 * 2 / 3 / 2])


def test_sem_censura_e_a_proporcao_simples():
    dias = np.arange(1, 101)
    c = kaplan_meier(dias, np.ones(100))
    assert c.em(30) == pytest.approx(0.70)
    assert c.mediana() == 50


def test_ignorar_os_abertos_subestima_o_tempo():
    """O motivo de o módulo existir, com um tempo verdadeiro conhecido."""
    rng = np.random.default_rng(11)
    verdade = rng.exponential(1000, 20_000)
    corte = rng.uniform(0, 1500, 20_000)
    visto, evento = np.minimum(verdade, corte), verdade <= corte
    ingenua = np.median(visto[evento])
    certa = kaplan_meier(visto, evento).mediana()
    assert certa == pytest.approx(1000 * np.log(2), rel=0.05)
    assert ingenua < 0.65 * certa


def test_intervalo_fica_entre_zero_e_um_e_cerca_a_curva():
    rng = np.random.default_rng(2)
    c = kaplan_meier(rng.exponential(10, 60), rng.random(60) < 0.7)
    assert (c.inferior >= 0).all()
    assert (c.superior <= 1).all()
    assert (c.inferior <= c.sobrevivencia + 1e-12).all()
    assert (c.superior >= c.sobrevivencia - 1e-12).all()


def test_mediana_nao_alcancada_e_none():
    assert kaplan_meier([1, 9, 9, 9], [1, 0, 0, 0]).mediana() is None


def test_antes_do_primeiro_evento_todos_seguem():
    assert kaplan_meier([5, 6], [1, 1]).em(2) == 1


def test_log_rank_de_grupos_iguais():
    d, e = [1, 2, 3, 4], [1, 1, 0, 1]
    estatistica, p = log_rank(d, e, d, e)
    assert estatistica == pytest.approx(0)
    assert p == pytest.approx(1)


def test_log_rank_separa_grupos_diferentes():
    rng = np.random.default_rng(4)
    _, p = log_rank(rng.exponential(10, 300), np.ones(300), rng.exponential(20, 300), np.ones(300))
    assert p < 0.001


def test_log_rank_acusa_diferenca_falsa_em_cerca_de_5_por_cento():
    rng = np.random.default_rng(9)
    falsos = sum(
        log_rank(rng.exponential(10, 80), np.ones(80), rng.exponential(10, 80), np.ones(80))[1]
        < 0.05
        for _ in range(400)
    )
    assert 0.02 <= falsos / 400 <= 0.09


@pytest.mark.parametrize(
    ("dias", "evento"), [([], []), ([1, 2], [1]), ([-1], [1]), ([np.nan], [1])]
)
def test_recusa_entrada_invalida(dias, evento):
    with pytest.raises(ValueError):
        kaplan_meier(dias, evento)


def test_log_rank_sem_evento():
    with pytest.raises(ValueError, match="nenhum evento"):
        log_rank([1], [0], [2], [0])


def test_incidencia_conferida_a_mao():
    # Dia 1: vira lei (1/4). Dia 2: arquivado. Dia 3: vira lei, resta 1/2 em risco
    # de 2 casos, então soma 1/2 * 1/2. Dia 4: aberto.
    r = incidencia_acumulada([1, 2, 3, 4], [1, 1, 1, 0], [1, 0, 1, 0])
    assert r.acumulada == pytest.approx([0.25, 0.25, 0.5])
    assert r.em(0) == 0


def test_incidencias_somadas_completam_a_sobrevivencia():
    rng = np.random.default_rng(6)
    dias, fim = rng.integers(1, 60, 500), rng.random(500) < 0.8
    lei = fim & (rng.random(500) < 0.3)
    a = incidencia_acumulada(dias, fim, lei)
    b = incidencia_acumulada(dias, fim, fim & ~lei)
    assert a.acumulada + b.acumulada + kaplan_meier(dias, fim).sobrevivencia == pytest.approx(1)


def test_tratar_concorrente_como_aberto_infla_a_taxa():
    rng = np.random.default_rng(8)
    lei, outro = rng.exponential(100, 20_000), rng.exponential(50, 20_000)
    dias, virou = np.minimum(lei, outro), lei < outro
    certa = incidencia_acumulada(dias, np.ones(20_000), virou).em(1e9)
    ingenua = 1 - kaplan_meier(dias, virou).em(300)
    assert certa == pytest.approx(1 / 3, abs=0.02)
    assert ingenua > 0.9


def test_incidencia_recusa_fim_incoerente():
    with pytest.raises(ValueError, match="entre os fins"):
        incidencia_acumulada([1, 2], [0, 1], [1, 0])
