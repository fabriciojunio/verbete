import argparse

import pytest

from verbete.adaptadores.modelo_em_disco import ModeloPronto, salvar
from verbete.aplicacao.treino import Divisao, ajustar_com_limiar
from verbete.interface import linha_de_comando as cli


@pytest.fixture
def pasta_do_modelo(tmp_path, registros, temas):
    m, limiares = ajustar_com_limiar(Divisao.por_ano(registros, 2022, 2023), temas)
    return salvar(ModeloPronto.de(m, temas, limiares, {"versao": "1"}), tmp_path / "modelo")


def test_classifica_pela_linha_de_comando(pasta_do_modelo, capsys):
    ementa = "Hospital com vacina e leito para o paciente"
    assert cli.main(["classificar", "--modelo", str(pasta_do_modelo), ementa]) == 0
    assert "Saúde" in capsys.readouterr().out


def test_avisa_quando_nao_sabe(pasta_do_modelo, capsys):
    assert cli.main(["classificar", "--modelo", str(pasta_do_modelo), "xilofone quartzo"]) == 0
    assert "revisão humana" in capsys.readouterr().out


def test_treina_e_guarda_o_modelo(tmp_path, monkeypatch, registros, temas, capsys):
    monkeypatch.setattr(cli.Base, "temas", lambda _: temas)
    monkeypatch.setattr(cli.Base, "corpus", lambda _, anos: registros)
    destino = tmp_path / "m"
    assert (
        cli.main(["treinar", "--teste", "2023", "--rodadas", "20", "--modelo", str(destino)]) == 0
    )
    assert "F1" in capsys.readouterr().out
    assert (destino / "ficha.json").exists()


def test_erro_conhecido_vira_mensagem_curta(tmp_path, capsys):
    assert cli.main(["treinar", "--base", str(tmp_path / "nada.duckdb")]) == 1
    erro = capsys.readouterr().err
    assert erro.startswith("erro: ")
    assert "Traceback" not in erro


def test_modelo_ausente(tmp_path, capsys):
    assert cli.main(["classificar", "--modelo", str(tmp_path), "qualquer ementa"]) == 1
    assert "falta ficha.json" in capsys.readouterr().err


@pytest.mark.parametrize(("texto", "anos"), [("2024", [2024]), ("2019-2021", [2019, 2020, 2021])])
def test_periodo(texto, anos):
    assert list(cli._anos(texto)) == anos


@pytest.mark.parametrize("texto", ["2021-2019", "abc", "2019-2020-2021", ""])
def test_periodo_invalido(texto):
    with pytest.raises(argparse.ArgumentTypeError):
        cli._anos(texto)


def test_carga_acusa_arquivo_alterado(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(cli.Bronze, "baixar_varios", lambda self, origens: list(origens))
    monkeypatch.setattr(cli.Bronze, "alterados", lambda self: ["proposicoes-2024.csv"])
    assert cli.main(["carregar", "--bronze", str(tmp_path), "--anos", "2024"]) == 1
    assert "proposicoes-2024.csv" in capsys.readouterr().err


def test_servidor_nao_confia_no_endereco_informado_pelo_cliente(monkeypatch):
    import uvicorn

    visto = {}
    monkeypatch.setattr(uvicorn, "run", lambda app, **k: visto.update(app=app, **k))
    assert cli.main(["servir", "--porta", "9000"]) == 0
    assert visto["proxy_headers"] is False
    assert visto["server_header"] is False
    assert visto["host"] == "127.0.0.1"


def test_imagem_usa_as_mesmas_protecoes_do_comando():
    from pathlib import Path

    texto = (Path(__file__).parents[1] / "Dockerfile").read_text("utf-8")
    assert "--no-proxy-headers" in texto
    assert "--no-server-header" in texto
    assert "USER 10001" in texto
