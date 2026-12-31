import io
import json
import urllib.error

import pytest

from verbete.adaptadores import camara
from verbete.adaptadores.camara import ClienteCamara, FalhaDaCamara


@pytest.fixture
def servidor(monkeypatch):
    """Troca a rede por uma lista de respostas e anota o que foi pedido."""
    pedidos, respostas = [], []

    def abrir(req, timeout):
        pedidos.append(req.full_url)
        r = respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return io.BytesIO(json.dumps(r).encode())

    monkeypatch.setattr(camara.urllib.request, "urlopen", abrir)
    monkeypatch.setattr(camara.time, "sleep", lambda _: None)
    return pedidos, respostas


def test_le_a_lista_oficial_de_temas(servidor):
    servidor[1].append({"dados": [{"cod": "56", "nome": "Saúde"}]})
    assert ClienteCamara().temas_oficiais() == {56: "Saúde"}


def test_tenta_de_novo_quando_a_rede_falha(servidor):
    pedidos, respostas = servidor
    respostas += [urllib.error.URLError("queda"), {"dados": []}]
    assert ClienteCamara().temas(1) == []
    assert len(pedidos) == 2


def test_desiste_depois_do_limite(servidor):
    servidor[1].extend([urllib.error.URLError("queda")] * 3)
    with pytest.raises(FalhaDaCamara, match="3 tentativas"):
        ClienteCamara(tentativas=3).detalhe(1)


def test_segue_as_paginas_ate_a_ultima(servidor):
    pedidos, respostas = servidor
    respostas += [
        {"dados": [{"id": 1}, {"id": 2}], "links": [{"rel": "next"}]},
        {"dados": [{"id": 3}], "links": []},
    ]
    assert [p["id"] for p in ClienteCamara().proposicoes(2024)] == [1, 2, 3]
    assert "pagina=2" in pedidos[1]


def test_para_no_maximo_pedido_e_em_pagina_vazia(servidor):
    servidor[1].append({"dados": [{"id": 1}, {"id": 2}], "links": [{"rel": "next"}]})
    assert len(ClienteCamara().proposicoes(2024, maximo=1)) == 1
    servidor[1].append({"dados": []})
    assert ClienteCamara().proposicoes(2024) == []


def test_coleta_devolve_a_falha_em_vez_de_esconder(servidor):
    servidor[1].extend([
        {"dados": {"siglaTipo": "PL", "numero": 9, "ano": 2024, "ementa": None}},
        {"dados": [{"tema": "Saúde"}, {"tema": None}]},
        urllib.error.URLError("queda"),
    ])
    avisos, passos = [], []
    registros, falhas = ClienteCamara(tentativas=1).coletar(
        [1, 2], progresso=lambda **k: passos.append(k), aviso=avisos.append
    )
    assert registros[0]["temas"] == ["Saúde"]
    assert registros[0]["ementa"] == ""
    assert [f["id"] for f in falhas] == [2]
    assert len(avisos) == 1
