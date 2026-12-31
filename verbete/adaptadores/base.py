"""Leitura da base analítica. Só leitura: quem escreve é o dbt."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pandas as pd


class BaseAusente(FileNotFoundError):
    """A base ainda não foi montada."""


class Base:
    def __init__(self, arquivo: Path) -> None:
        self.arquivo = Path(arquivo)

    def consultar(self, sql: str, parametros: Sequence = ()) -> pd.DataFrame:
        import duckdb

        if not self.arquivo.exists():
            raise BaseAusente(
                f"{self.arquivo} não existe. Rode: verbete carregar && verbete transformar"
            )
        with duckdb.connect(str(self.arquivo), read_only=True) as conexao:
            return conexao.execute(sql, list(parametros)).df()

    def temas(self) -> list[str]:
        return self.consultar("select tema from ouro.dim_tema order by tema")["tema"].tolist()

    def ids_em_lote(self, minimo: int = 50) -> set[int]:
        """Propostas de dias em que o mesmo partido e estado assinou `minimo` ou mais.

        Lote costuma vir de um gabinete só, com textos parecidos. Serve para medir
        se a nota do modelo depende deles.
        """
        tabela = self.consultar(
            """
            select p.id_proposicao
            from prata.prata_proposicoes as p
            join prata.prata_autorias as a using (id_proposicao)
            where a.ordem = 1 and a.tipo_autor = 'deputado'
            qualify count(*) over (partition by p.apresentada_em::date, a.partido, a.uf) >= ?
            """,
            [minimo],
        )
        return set(tabela["id_proposicao"].tolist())

    def corpus(self, anos: Sequence[int]) -> list[dict]:
        """Proposições com tema, na ordem em que foram apresentadas."""
        tabela = self.consultar(
            """
            select
                f.id_proposicao as id, f.ano, p.apresentada_em,
                p.ementa, p.ementa_detalhada, p.palavras_da_indexacao as keywords,
                list(d.tema order by d.tema) as temas
            from ouro.fato_proposicao as f
            join prata.prata_proposicoes as p using (id_proposicao)
            join ouro.ponte_proposicao_tema as t using (id_proposicao)
            join ouro.dim_tema as d using (id_tema)
            where list_contains(?, f.ano)
            group by all
            order by p.apresentada_em, id
            """,
            [list(anos)],
        )
        registros = tabela.to_dict("records")
        for r in registros:
            r["temas"] = list(r["temas"])
            for campo in ("ementa_detalhada", "keywords"):
                if not isinstance(r[campo], str):
                    r[campo] = ""
        return registros
