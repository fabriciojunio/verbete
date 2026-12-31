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
