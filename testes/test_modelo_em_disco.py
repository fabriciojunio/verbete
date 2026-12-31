import json

import numpy as np
import pytest

from verbete.adaptadores.modelo_em_disco import (
    ModeloInvalido,
    ModeloPronto,
    carregar,
    salvar,
)
from verbete.aplicacao.treino import Divisao, ajustar_com_limiar, textos


@pytest.fixture
def treinado(registros, temas):
    return ajustar_com_limiar(Divisao.por_ano(registros, 2022, 2023), temas)


@pytest.fixture
def pronto(treinado, temas):
    return ModeloPronto.de(*treinado[:1], temas, treinado[1], {"versao": "teste"})


def test_ida_e_volta_da_o_mesmo_escore(tmp_path, treinado, pronto, registros):
    x = textos(registros)
    salvar(pronto, tmp_path)
    assert carregar(tmp_path).escores(x) == pytest.approx(treinado[0].escores(x), abs=1e-5)


def test_nenhum_arquivo_e_pickle(tmp_path, pronto):
    salvar(pronto, tmp_path)
    assert {a.name for a in tmp_path.iterdir()} == {"ficha.json", "vocabulario.json", "pesos.npz"}
    with np.load(tmp_path / "pesos.npz", allow_pickle=False) as pesos:
        assert all(pesos[n].dtype != object for n in pesos.files)


@pytest.mark.parametrize("nome", ["pesos.npz", "vocabulario.json"])
def test_recusa_arquivo_alterado(tmp_path, pronto, nome):
    salvar(pronto, tmp_path)
    with (tmp_path / nome).open("ab") as f:
        f.write(b" ")
    with pytest.raises(ModeloInvalido, match="SHA-256"):
        carregar(tmp_path)


def test_recusa_outro_formato(tmp_path, pronto):
    salvar(pronto, tmp_path)
    ficha = json.loads((tmp_path / "ficha.json").read_text("utf-8")) | {"formato": 99}
    (tmp_path / "ficha.json").write_text(json.dumps(ficha), "utf-8")
    with pytest.raises(ModeloInvalido, match="formato"):
        carregar(tmp_path)


def test_recusa_pasta_vazia_e_ficha_ilegivel(tmp_path):
    with pytest.raises(ModeloInvalido, match="falta"):
        carregar(tmp_path)
    (tmp_path / "ficha.json").write_text("{", "utf-8")
    with pytest.raises(ModeloInvalido, match="ilegível"):
        carregar(tmp_path)


def test_recusa_pesos_de_tamanho_errado(pronto):
    with pytest.raises(ModeloInvalido, match="limiares"):
        ModeloPronto(
            pronto.temas,
            pronto.vocabulario,
            pronto.idf,
            pronto.coeficientes,
            pronto.interceptos,
            pronto.limiares[:-1],
        )


def test_explicacao_so_usa_termo_do_texto(pronto, temas):
    termos = pronto.explicar("hospital vacina programa", temas.index("Saúde"))
    assert termos
    assert all(set(t["termo"].split()) <= {"hospital", "vacina", "programa"} for t in termos)
    assert termos == sorted(termos, key=lambda t: -t["contribuicao"])


def test_texto_sem_termo_conhecido_nao_explica_nada(pronto):
    assert pronto.explicar("xyz", 0) == []


def test_tema_sem_caso_no_treino_tem_escore_zero(registros, temas):
    todos = [*temas, "Tema raro"]
    modelo, limiares = ajustar_com_limiar(Divisao.por_ano(registros, 2022, 2023), todos)
    pronto = ModeloPronto.de(modelo, todos, limiares, {})
    assert pronto.escores(["hospital vacina"])[0, -1] == pytest.approx(0, abs=1e-12)
