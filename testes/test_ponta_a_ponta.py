"""Da amostra bruta até a resposta da API, com o dbt de verdade."""

import json
from pathlib import Path

import duckdb
import pytest
from fastapi.testclient import TestClient

from verbete.interface import linha_de_comando as cli
from verbete.interface.api import app_do_ambiente

AMOSTRA = Path(__file__).parent / "dados" / "bronze"
ANALISES = Path(__file__).parents[1] / "analises"


@pytest.fixture(scope="module")
def pasta(tmp_path_factory):
    p = tmp_path_factory.mktemp("projeto")
    assert cli.main(["transformar", "--base", str(p / "b.duckdb"), "--bronze", str(AMOSTRA)]) == 0
    return p


def _um(pasta, sql):
    with duckdb.connect(str(pasta / "b.duckdb"), read_only=True) as c:
        return c.execute(sql).fetchone()[0]


def test_base_conta_o_que_a_amostra_tem(pasta):
    entrada = _um(pasta, "select count(*) from prata.prata_entrada")
    assert entrada == 750
    assert entrada == _um(
        pasta,
        """
        select (select count(*) from prata.prata_proposicoes)
             + (select count(*) from prata.prata_rejeitadas)""",
    )


def test_soma_dos_votos_e_o_placar_oficial(pasta):
    assert _um(pasta, "select count(*) from prata.prata_votacoes") == 24
    assert _um(pasta, "select sum(sim) from prata.prata_votos_por_partido") == _um(
        pasta, "select sum(votos_sim) from prata.prata_votacoes"
    )


def test_a_amostra_publicada_nao_tem_nome_de_pessoa():
    for arquivo in AMOSTRA.glob("proposicoesAutores-*.csv"):
        with duckdb.connect() as c:
            nomes = c.execute(
                f"select count(*) from read_csv('{arquivo.as_posix()}', delim=';', all_varchar=true) "
                "where coalesce(nomeAutor, '') <> '' or coalesce(idDeputadoAutor, '') <> ''"
            ).fetchone()[0]
        assert nomes == 0
    for arquivo in AMOSTRA.glob("votacoesVotos-*.csv"):
        assert "bandep" not in arquivo.read_text("utf-8")


def test_treina_e_responde_pela_api(pasta, monkeypatch):
    modelo = pasta / "modelo"
    base = ["--base", str(pasta / "b.duckdb")]
    assert (
        cli.main(["treinar", *base, "--teste", "2024", "--rodadas", "50", "--modelo", str(modelo)])
        == 0
    )
    ficha = json.loads((modelo / "ficha.json").read_text("utf-8"))
    # Com 250 proposições no treino o modelo é fraco; ele só precisa ganhar de
    # procurar a palavra, que não aprende nada.
    assert ficha["ganho_sobre_palavra_chave"]["micro_f1"]["valor"] > 0

    monkeypatch.setenv("VERBETE_MODELO", str(modelo))
    r = TestClient(app_do_ambiente()).post(
        "/v1/classificar",
        json={"ementas": ["Institui o piso salarial dos profissionais de enfermagem"]},
    )
    assert r.status_code == 200
    assert r.json()["versao_do_modelo"].endswith("+2024")


@pytest.mark.parametrize("arquivo", sorted(ANALISES.glob("*.sql")), ids=lambda a: a.stem)
def test_analise_em_sql_roda_e_explica_a_pergunta(pasta, arquivo):
    texto = arquivo.read_text("utf-8")
    assert texto.startswith("-- Pergunta:")
    with duckdb.connect(str(pasta / "b.duckdb"), read_only=True) as c:
        colunas = [d[0] for d in c.execute(texto).description]
    assert len(colunas) >= 4
