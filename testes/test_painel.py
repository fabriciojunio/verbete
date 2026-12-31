import json
import math

import duckdb
import pytest

from verbete.adaptadores.base import Base
from verbete.aplicacao.painel import (
    chance_de_virar_lei,
    deriva_dos_temas,
    gravar,
    montar,
)


@pytest.fixture
def base(tmp_path):
    arquivo = tmp_path / "b.duckdb"
    with duckdb.connect(str(arquivo)) as c:
        c.execute("""
            create schema prata; create schema ouro; create schema marts;
            create table ouro.dim_tempo as
                select strftime(d, '%Y%m%d')::int id_tempo, d::date as data, strftime(d, '%Y-%m') ano_mes
                from range(timestamp '2022-01-01', timestamp '2025-01-01', interval 1 day) t(d);
            create table ouro.dim_tema as select * from (values (1, 'Saúde', false), (2, 'Educação', false), (3, 'Raro', true)) t(id_tema, tema, volume_baixo);
            create table ouro.fato_proposicao as
                select i as id_proposicao, 2022 + i % 3 as ano, (2022 + i % 3) * 10000 + 301 as id_tempo from range(300) t(i);
            create table ouro.ponte_proposicao_tema as
                select id_proposicao, case when ano = 2024 and id_proposicao % 5 > 0 then 2 else 1 end as id_tema from ouro.fato_proposicao;
            create table prata.prata_votacoes as select 1 as id_votacao;
            create table prata.prata_votos_por_partido as select 1 id_votacao, 'AB' partido, 3 sim, 2 nao, 0 obstrucao, 1 outros;
            create table prata.prata_rejeitadas as select 1 as id_proposicao where false;
            create table prata.prata_proposicoes as select timestamp '2024-12-30' as atualizada_em;
            create table marts.mart_tema_mes as
                select t.tema, m.ano_mes, 1 as proposicoes from ouro.dim_tema t cross join (select distinct ano_mes from ouro.dim_tempo) m;
            create table marts.mart_tempo_de_tramitacao as select * from (values
                ('deputado', 'virou lei', 100), ('deputado', 'aberto', 900), ('deputado', 'outro fim', 50), ('deputado', 'perdido de vista', 5),
                ('senado', 'virou lei', 10), ('executivo', 'virou lei', 10)) t(autor, resultado, dias);
            create table marts.mart_coorte_desfecho as select 2022 ano, 1 prazo_em_anos, 100 projetos, 1 viraram_lei, 0.01 taxa;
            create table marts.mart_partido_votacao as select 'AB' partido, 2024 ano, 0.9 coesao_media, null::double alinhamento_ao_governo;
            create table marts.mart_partido_tema as select 'AB' partido, 'Saúde' tema, 20 proposicoes, 1.5 indice_de_foco, 1 ordem;
        """)
    return Base(arquivo)


@pytest.fixture
def resultados(tmp_path):
    intervalo = {"micro_f1": {"valor": 0.6, "de": 0.5, "ate": 0.7}}
    metrica = {
        "intervalo": intervalo,
        "por_rotulo": [
            {"rotulo": "Saúde", "apoio": 3, "precisao": 1.0, "revocacao": 1.0, "f1": 1.0, "vp": 3},
            {"rotulo": "Raro", "apoio": 0, "precisao": 0.0, "revocacao": 0.0, "f1": 0.0, "vp": 0},
        ],
    }
    arquivo = tmp_path / "r.json"
    arquivo.write_text(
        json.dumps(
            {
                "ano_de_teste": 2024,
                "divisao": {"teste": 3},
                "metricas": dict.fromkeys(
                    ("sempre_os_frequentes", "por_palavra_chave", "tfidf_linear"), metrica
                ),
                "ano_a_ano": [],
                "curva_de_aprendizado": [],
            }
        ),
        "utf-8",
    )
    return arquivo


def test_monta_e_grava_um_json_que_o_navegador_le(base, resultados, tmp_path):
    destino = gravar(montar(base, resultados), tmp_path / "saida" / "dados.json")
    texto = destino.read_text("utf-8")
    assert "NaN" not in texto
    dados = json.loads(texto)
    assert dados["resumo"]["proposicoes"] == 300
    assert dados["resumo"]["votos"] == 6
    assert dados["partidos"][0]["alinhamento_ao_governo"] is None
    assert sum(dados["volume"]["total"]) == 300


def test_tema_sem_caso_no_teste_nao_aparece_como_zero(base, resultados):
    assert [t["rotulo"] for t in montar(base, resultados)["modelo"]["por_tema"]] == ["Saúde"]


def test_parte_dos_temas_soma_um_por_ano(base, resultados):
    soma = {}
    for t in montar(base, resultados)["temas_por_ano"]:
        soma[t["ano"]] = soma.get(t["ano"], 0) + t["parte"]
    assert all(v == pytest.approx(1, abs=1e-3) for v in soma.values())


def test_projeto_perdido_de_vista_nao_entra_na_chance(base):
    d = chance_de_virar_lei(base)["autores"]["deputado"]
    assert d["projetos"] == 3
    # Um sai aos 50 dias por outro fim; dos 2 restantes, um vira lei aos 100.
    assert d["valores"][-1] == pytest.approx(1 / 3, abs=1e-4)


def test_deriva_acusa_mudanca_de_pauta(base):
    r = deriva_dos_temas(base)
    assert [x["ano"] for x in r] == [2024]
    assert r[0]["faixa"] == "alerta"


def test_recusa_gravar_numero_invalido(tmp_path):
    with pytest.raises(ValueError):
        gravar({"x": math.nan}, tmp_path / "d.json")
