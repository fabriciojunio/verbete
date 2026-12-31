import json
import logging

import pytest
from fastapi.testclient import TestClient

from verbete.adaptadores.modelo_em_disco import ModeloPronto, salvar
from verbete.aplicacao.treino import Divisao, ajustar_com_limiar
from verbete.interface.api import Configuracao, app_do_ambiente, criar_app


@pytest.fixture
def modelo(registros, temas):
    m, limiares = ajustar_com_limiar(Divisao.por_ano(registros, 2022, 2023), temas)
    return ModeloPronto.de(m, temas, limiares, {"versao": "9.9.9"})


@pytest.fixture
def cliente(modelo):
    return TestClient(criar_app(modelo, Configuracao(por_minuto=10_000)))


def test_classifica_e_explica(cliente):
    r = cliente.post(
        "/v1/classificar", json={"ementas": ["hospital com vacina e leito para paciente"]}
    )
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["versao_do_modelo"] == "9.9.9"
    previsto = corpo["resultados"][0]
    assert previsto["responde"]
    assert previsto["temas"][0]["tema"] == "Saúde"
    assert "hospital" in " ".join(m["termo"] for m in previsto["temas"][0]["motivos"])


def test_acento_e_maiuscula_nao_mudam_a_resposta(cliente):
    a, b = (
        cliente.post("/v1/classificar", json={"ementas": [t]}).json()["resultados"]
        for t in ("medico no hospital publico", "MÉDICO no Hospital Público")
    )
    assert a == b


def test_texto_estranho_ao_modelo_nao_inventa_tema(modelo):
    """Com limiar baixo, só o intercepto já bastava para responder um tema."""
    modelo.limiares[:] = 0.05
    c = TestClient(criar_app(modelo))
    r = c.post("/v1/classificar", json={"ementas": ["xilofone quartzo zebra"]}).json()
    assert r["resultados"][0]["temas"] == []
    assert r["resultados"][0]["responde"] is False


def test_saude_temas_e_ficha(cliente, temas):
    assert cliente.get("/health").json() == {"estado": "ok"}
    assert cliente.get("/ready").json()["temas"] == len(temas)
    assert cliente.get("/v1/temas").json() == {"temas": temas}
    assert cliente.get("/v1/modelo").json()["versao"] == "9.9.9"


@pytest.mark.parametrize(
    "corpo",
    [
        {},
        {"ementas": []},
        {"ementas": ["curta"]},
        {"ementas": ["x" * 5001]},
        {"ementas": ["ementa com tamanho bom"] * 21},
        {"ementas": "ementa fora de lista"},
        {"ementas": [123]},
        {"ementas": ["ementa com tamanho bom"], "admin": True},
    ],
)
def test_recusa_entrada_invalida(cliente, corpo):
    assert cliente.post("/v1/classificar", json=corpo).status_code == 422


def test_erro_de_validacao_nao_devolve_o_texto(cliente):
    r = cliente.post("/v1/classificar", json={"ementas": ["segredo" + "x" * 5000]})
    assert "segredo" not in r.text


def test_documentacao_fica_desligada_por_padrao(cliente, modelo):
    assert cliente.get("/docs").status_code == 404
    assert cliente.get("/openapi.json").status_code == 404
    aberta = TestClient(criar_app(modelo, Configuracao(mostrar_documentacao=True)))
    assert aberta.get("/openapi.json").status_code == 200


def test_sobe_com_a_configuracao_do_ambiente(tmp_path, modelo, monkeypatch):
    salvar(modelo, tmp_path)
    monkeypatch.setenv("VERBETE_MODELO", str(tmp_path))
    monkeypatch.setenv("VERBETE_PEDIDOS_POR_MINUTO", "5")
    assert TestClient(app_do_ambiente()).get("/ready").status_code == 200


def test_log_tem_metodo_e_status_sem_o_conteudo(cliente, caplog):
    with caplog.at_level(logging.INFO, "verbete.api"):
        cliente.post("/v1/classificar", json={"ementas": ["hospital sigiloso do paciente"]})
    linha = json.loads(caplog.records[-1].message)
    assert linha["metodo"] == "POST"
    assert linha["status"] == 200
    assert "sigiloso" not in caplog.text
