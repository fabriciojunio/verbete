"""Recorta uma amostra pequena da base bruta para os testes de ponta a ponta.

A amostra é real, então os testes pegam o que dado inventado não teria: tema
faltando, autor sem partido, numeração herdada. Nome, foto e identificador de
deputado são apagados antes de o arquivo entrar no repositório.

Uso, com a base já carregada:
    python testes/gerar_amostra.py
"""

from pathlib import Path

import duckdb

ORIGEM = Path("dados/bronze")
DESTINO = Path(__file__).parent / "dados" / "bronze"
ANOS = (2022, 2023, 2024)
PROPOSICOES = 250
VOTACOES = 8


def _ler(conjunto: str, ano: int) -> str:
    return (
        f"read_csv('{(ORIGEM / f'{conjunto}-{ano}.csv').as_posix()}', delim=';', quote='\"', "
        "header=true, all_varchar=true)"
    )


def _gravar(c, conjunto: str, ano: int, consulta: str) -> None:
    destino = (DESTINO / f"{conjunto}-{ano}.csv").as_posix()
    c.execute(
        f"copy ({consulta}) to '{destino}' (header, delimiter ';', quote '\"', force_quote *)"
    )


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    with duckdb.connect() as c:
        for ano in ANOS:
            # `hash` dá sempre o mesmo sorteio, sem depender da ordem de leitura.
            c.execute(f"""
                create or replace temp table ids as
                select id from {_ler("proposicoes", ano)}
                where siglaTipo in ('PL', 'PLP', 'PEC')
                order by hash(id) limit {PROPOSICOES}
            """)
            _gravar(
                c,
                "proposicoes",
                ano,
                f"""
                select * replace ('' as ultimoStatus_despacho, '' as ultimoStatus_uriRelator)
                from {_ler("proposicoes", ano)} semi join ids using (id) order by id""",
            )
            _gravar(
                c,
                "proposicoesTemas",
                ano,
                f"""
                select * from {_ler("proposicoesTemas", ano)}
                where split_part(uriProposicao, '/', -1) in (select id from ids) order by all""",
            )
            _gravar(
                c,
                "proposicoesAutores",
                ano,
                f"""
                select * replace ('' as nomeAutor, '' as idDeputadoAutor, '' as uriAutor)
                from {_ler("proposicoesAutores", ano)}
                where idProposicao in (select id from ids) order by idProposicao, ordemAssinatura::int""",
            )
            c.execute(f"""
                create or replace temp table vots as
                select id from {_ler("votacoes", ano)}
                where siglaOrgao = 'PLEN' and votosSim::int + votosNao::int > 200
                order by hash(id) limit {VOTACOES}
            """)
            _gravar(
                c,
                "votacoes",
                ano,
                f"select * from {_ler('votacoes', ano)} semi join vots using (id) order by id",
            )
            _gravar(
                c,
                "votacoesOrientacoes",
                ano,
                f"""
                select * from {_ler("votacoesOrientacoes", ano)}
                where idVotacao in (select id from vots) order by all""",
            )
            _gravar(
                c,
                "votacoesVotos",
                ano,
                f"""
                select idVotacao, '' as uriVotacao, dataHoraVoto, voto, '' as deputado_id,
                       '' as deputado_uri, '' as deputado_nome, deputado_siglaPartido,
                       '' as deputado_uriPartido, deputado_siglaUf, deputado_idLegislatura,
                       '' as deputado_urlFoto
                from {_ler("votacoesVotos", ano)}
                where idVotacao in (select id from vots)
                order by idVotacao, deputado_siglaPartido, voto, deputado_siglaUf, dataHoraVoto""",
            )


if __name__ == "__main__":
    main()
