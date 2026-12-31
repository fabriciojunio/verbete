import numpy as np
import pytest

from verbete.aplicacao.treino import Divisao, comparar, primeiras_por_ano, textos


def test_divisao_nao_mistura_os_anos(registros):
    d = Divisao.por_ano(registros, 2022, 2023)
    assert {r["ano"] for r in d.treino} == {2021}
    assert {r["ano"] for r in d.validacao} == {2022}
    assert {r["ano"] for r in d.teste} == {2023}
    assert d.tamanhos() == {"treino": 150, "validacao": 150, "teste": 150}


def test_recusa_validacao_depois_do_teste(registros):
    with pytest.raises(ValueError, match="antes"):
        Divisao.por_ano(registros, 2023, 2022)


def test_recusa_divisao_vazia(registros):
    with pytest.raises(ValueError, match="teste"):
        Divisao.por_ano(registros, 2022, 2030)


def test_texto_do_modelo_nao_leva_a_indexacao(registros):
    r = {**registros[0], "keywords": "palavrasecreta"}
    assert "palavrasecreta" not in textos([r])[0]
    assert "palavrasecreta" in textos([r], com_indexacao=True)[0]


def test_modelo_ganha_das_linhas_de_base(registros, temas):
    r = comparar(Divisao.por_ano(registros, 2022, 2023), temas, rodadas=100)
    m = r["metricas"]
    assert m["tfidf_linear"]["micro_f1"] > 0.95
    assert m["tfidf_linear"]["micro_f1"] > m["por_palavra_chave"]["micro_f1"]
    assert r["ganho_sobre_palavra_chave"]["micro_f1"]["de"] > 0


def test_limiar_nao_olha_o_teste(registros, temas):
    """Trocar os rótulos do teste não pode mudar nada do que foi treinado."""
    a = comparar(Divisao.por_ano(registros, 2022, 2023), temas, rodadas=10)
    trocados = [
        {**r, "temas": [temas[0]]} if r["ano"] == 2023 else r for r in registros
    ]
    b = comparar(Divisao.por_ano(trocados, 2022, 2023), temas, rodadas=10)
    assert np.array_equal(a["limiares"], b["limiares"])
    assert np.array_equal(a["escores"], b["escores"])


def test_primeiras_por_ano_segue_o_identificador(registros):
    embaralhados = [registros[i] for i in np.random.default_rng(1).permutation(len(registros))]
    r = primeiras_por_ano(embaralhados, 2)
    assert [x["id"] for x in r] == [2021000, 2021001, 2022000, 2022001, 2023000, 2023001]


def test_ganho_pareado_bate_com_a_subtracao(registros, temas):
    """Previsão e rótulo na mesma ordem: a diferença pareada é a diferença simples."""
    r = comparar(Divisao.por_ano(registros, 2022, 2023), temas, rodadas=10)
    m = r["metricas"]
    direto = m["tfidf_linear"]["micro_f1"] - m["por_palavra_chave"]["micro_f1"]
    assert r["ganho_sobre_palavra_chave"]["micro_f1"]["valor"] == pytest.approx(direto)
