"""A carga dos arquivos da Câmara, com um servidor de mentira."""

from __future__ import annotations

import io
import urllib.error

import pytest

from verbete.adaptadores import arquivos
from verbete.adaptadores.arquivos import Bronze, CargaRecusada, Origem

CSV = b'\xef\xbb\xbf"id";"ementa"\r\n"1";"Institui"\r\n'


class Resposta(io.BytesIO):
    def __init__(self, corpo: bytes, etag: str = '"v1"', tamanho: int | None = None):
        super().__init__(corpo)
        self.headers = {
            "ETag": etag,
            "Content-Length": str(len(corpo) if tamanho is None else tamanho),
            "Last-Modified": "Thu, 31 Dec 2026 04:34:27 GMT",
        }


class Portal:
    """Responde como o portal: 304 quando o ETag enviado é o atual."""

    def __init__(self, corpo: bytes = CSV, etag: str = '"v1"', tamanho=None):
        self.corpo, self.etag, self.tamanho = corpo, etag, tamanho
        self.pedidos = []

    def __call__(self, pedido, tempo_limite):
        self.pedidos.append(pedido)
        if pedido.get_header("If-none-match") == self.etag:
            raise urllib.error.HTTPError(pedido.full_url, 304, "", {}, None)
        return Resposta(self.corpo, self.etag, self.tamanho)


ORIGEM = Origem("proposicoes", 2024)


def test_baixa_e_registra_o_recibo(tmp_path):
    bronze = Bronze(tmp_path, abrir=Portal())
    recibo, novo = bronze.baixar(ORIGEM)
    assert novo
    assert (tmp_path / "proposicoes-2024.csv").read_bytes() == CSV
    assert bronze.manifesto()["proposicoes-2024.csv"]["sha256"] == recibo.sha256


def test_mesmo_etag_nao_transfere_de_novo(tmp_path):
    bronze = Bronze(tmp_path, abrir=Portal())
    primeiro, _ = bronze.baixar(ORIGEM)
    segundo, novo = bronze.baixar(ORIGEM)
    assert not novo
    assert segundo == primeiro


def test_etag_novo_substitui_o_arquivo(tmp_path):
    portal = Portal()
    bronze = Bronze(tmp_path, abrir=portal)
    bronze.baixar(ORIGEM)
    portal.corpo, portal.etag = CSV + b'"2";"Altera"\r\n', '"v2"'
    recibo, novo = bronze.baixar(ORIGEM)
    assert novo
    assert recibo.etag == '"v2"'


def test_arquivo_apagado_e_baixado_mesmo_com_etag_igual(tmp_path):
    bronze = Bronze(tmp_path, abrir=Portal())
    bronze.baixar(ORIGEM)
    (tmp_path / ORIGEM.nome).unlink()
    _, novo = bronze.baixar(ORIGEM)
    assert novo


def test_transferencia_incompleta_nao_toca_na_versao_anterior(tmp_path):
    portal = Portal()
    bronze = Bronze(tmp_path, abrir=portal)
    bronze.baixar(ORIGEM)
    portal.corpo, portal.etag, portal.tamanho = CSV[:20], '"v2"', len(CSV)
    with pytest.raises(CargaRecusada, match="anunciou"):
        bronze.baixar(ORIGEM)
    assert (tmp_path / ORIGEM.nome).read_bytes() == CSV
    assert not list(tmp_path.glob("*.parcial"))


def test_pagina_de_erro_com_codigo_200_e_recusada(tmp_path):
    bronze = Bronze(tmp_path, abrir=Portal(b"<html>manutencao</html>"))
    with pytest.raises(CargaRecusada, match="não parece"):
        bronze.baixar(ORIGEM)
    assert bronze.manifesto() == {}


def test_arquivo_acima_do_limite_e_recusado(tmp_path, monkeypatch):
    monkeypatch.setattr(arquivos, "TAMANHO_MAXIMO", 10)
    with pytest.raises(CargaRecusada, match="limite"):
        Bronze(tmp_path, abrir=Portal()).baixar(ORIGEM)


@pytest.mark.parametrize("conjunto", ["../segredos", "deputados", ""])
def test_conjunto_fora_da_lista_e_recusado(conjunto):
    with pytest.raises(ValueError, match="conjunto"):
        Origem(conjunto, 2024)


@pytest.mark.parametrize("ano", [1800, 2101])
def test_ano_fora_do_intervalo_e_recusado(ano):
    with pytest.raises(ValueError, match="ano"):
        Origem("proposicoes", ano)


def test_adulteracao_no_disco_aparece(tmp_path):
    bronze = Bronze(tmp_path, abrir=Portal())
    bronze.baixar(ORIGEM)
    assert bronze.alterados() == []
    (tmp_path / ORIGEM.nome).write_bytes(CSV + b"x")
    assert bronze.alterados() == [ORIGEM.nome]


def test_erro_do_servidor_nao_vira_sucesso(tmp_path):
    def cai(pedido, tempo_limite):
        raise urllib.error.HTTPError(pedido.full_url, 503, "", {}, None)

    with pytest.raises(urllib.error.HTTPError):
        Bronze(tmp_path, abrir=cai).baixar(ORIGEM)


def test_varios_avisam_o_que_aconteceu(tmp_path):
    avisos = []
    bronze = Bronze(tmp_path, abrir=Portal())
    origens = [Origem("proposicoes", a) for a in (2023, 2024)]
    assert len(bronze.baixar_varios(origens, avisar=avisos.append)) == 2
    assert all("baixado" in a for a in avisos)
