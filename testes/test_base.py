import duckdb
import pytest

from verbete.adaptadores.base import Base, BaseAusente


@pytest.fixture
def base(tmp_path):
    arquivo = tmp_path / "b.duckdb"
    with duckdb.connect(str(arquivo)) as c:
        c.execute("""
            create schema prata; create schema ouro;
            create table ouro.dim_tema as select * from (values (1,'Saúde'),(2,'Educação')) t(id_tema, tema);
            create table ouro.fato_proposicao as select * from (values (10,2023),(11,2024)) t(id_proposicao, ano);
            create table ouro.ponte_proposicao_tema as select * from (values (10,1),(10,2),(11,1)) t(id_proposicao, id_tema);
            create table prata.prata_proposicoes as select * from (values
                (10, timestamp '2023-02-01', 'ementa a', null, null),
                (11, timestamp '2024-02-01', 'ementa b', 'detalhe', 'indexação')
            ) t(id_proposicao, apresentada_em, ementa, ementa_detalhada, palavras_da_indexacao);
            create table prata.prata_autorias as select * from (values
                (10, 1, 'deputado', 'AA', 'SP'), (11, 1, 'deputado', 'AA', 'SP')
            ) t(id_proposicao, ordem, tipo_autor, partido, uf);
        """)
    return Base(arquivo)


def test_corpus_junta_os_temas_em_ordem(base):
    r = base.corpus([2023, 2024])
    assert [x["id"] for x in r] == [10, 11]
    assert r[0]["temas"] == ["Educação", "Saúde"]
    assert r[0]["keywords"] == ""


def test_corpus_filtra_o_ano(base):
    assert [x["id"] for x in base.corpus([2024])] == [11]


def test_temas_em_ordem_alfabetica(base):
    assert base.temas() == ["Educação", "Saúde"]


def test_base_e_so_leitura(base):
    with pytest.raises(duckdb.InvalidInputException):
        base.consultar("create table x (a int)")


def test_avisa_quando_a_base_nao_existe(tmp_path):
    with pytest.raises(BaseAusente, match="verbete carregar"):
        Base(tmp_path / "nada.duckdb").temas()


def test_lote_conta_mesmo_dia_partido_e_estado(base):
    with duckdb.connect(str(base.arquivo)) as c:
        c.execute("""
            insert into prata.prata_proposicoes values
                (12, timestamp '2024-02-01 18:00', 'ementa c', null, null),
                (13, timestamp '2024-02-01 19:00', 'ementa d', null, null);
            insert into prata.prata_autorias values
                (12, 1, 'deputado', 'AA', 'SP'), (12, 2, 'deputado', 'BB', 'RJ'),
                (13, 1, 'deputado', 'AA', 'RJ');
        """)
    assert base.ids_em_lote(2) == {11, 12}
    assert base.ids_em_lote(3) == set()
