"""Junta os números do painel em um único arquivo, só com dados agregados.

O painel é uma página estática. Ela não consulta banco nem API: recebe este
arquivo pronto. Assim não há servidor para manter nem consulta aberta ao público.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from verbete.adaptadores.base import Base
from verbete.dominio.deriva import faixa, psi
from verbete.dominio.sobrevivencia import incidencia_acumulada

AUTORES = ("deputado", "senado", "executivo")
MARCOS = tuple(range(0, 2191, 30))


def _linhas(tabela) -> list[dict]:
    """Registros prontos para JSON: sem NaN, que não existe no formato."""
    return [{k: _valor(v) for k, v in linha.items()} for linha in tabela.to_dict("records")]


def _valor(v):
    if isinstance(v, np.generic):
        v = v.item()
    if isinstance(v, float):
        return round(v, 4) if math.isfinite(v) else None
    return v


def resumo(base: Base) -> dict:
    linha = base.consultar("""
        select
            (select count(*) from ouro.fato_proposicao) as proposicoes,
            (select count(*) from prata.prata_votacoes) as votacoes,
            (select sum(sim + nao + obstrucao + outros)::integer from prata.prata_votos_por_partido) as votos,
            (select count(*) from prata.prata_rejeitadas) as rejeitadas,
            (select strftime(max(atualizada_em), '%Y-%m-%d') from prata.prata_proposicoes) as base_de
    """)
    return _linhas(linha)[0]


def volume_mensal(base: Base) -> dict:
    """Meses em lista única e uma série por tema, para o arquivo ficar pequeno."""
    t = base.consultar("""
        select tema, ano_mes, proposicoes from marts.mart_tema_mes
        order by tema, ano_mes
    """)
    total = base.consultar("""
        select d.ano_mes, count(*) as n
        from ouro.fato_proposicao join ouro.dim_tempo as d using (id_tempo)
        group by 1
    """)
    meses = sorted(t["ano_mes"].unique())
    por_mes = dict(zip(total["ano_mes"], total["n"], strict=True))
    return {
        "meses": meses,
        "total": [int(por_mes.get(m, 0)) for m in meses],
        "temas": {tema: [int(x) for x in g["proposicoes"]] for tema, g in t.groupby("tema")},
    }


def temas_por_ano(base: Base) -> list[dict]:
    return _linhas(
        base.consultar("""
        with contagem as (
            select d.tema, f.ano, count(*) as n
            from ouro.ponte_proposicao_tema
            join ouro.fato_proposicao as f using (id_proposicao)
            join ouro.dim_tema as d using (id_tema)
            group by d.tema, f.ano
        )
        select *, n / sum(n) over (partition by ano)::double as parte
        from contagem
        order by tema, ano
    """)
    )


def chance_de_virar_lei(base: Base) -> dict:
    t = base.consultar("""
        select autor, resultado, dias from marts.mart_tempo_de_tramitacao
        where resultado <> 'perdido de vista'
    """)
    curvas = {}
    for autor in AUTORES:
        g = t[t["autor"] == autor]
        curva = incidencia_acumulada(
            g["dias"], g["resultado"] != "aberto", g["resultado"] == "virou lei"
        )
        curvas[autor] = {
            "projetos": len(g),
            "viraram_lei": int((g["resultado"] == "virou lei").sum()),
            "valores": [round(curva.em(d), 5) for d in MARCOS],
        }
    return {"dias": list(MARCOS), "autores": curvas}


def deriva_dos_temas(base: Base) -> list[dict]:
    """Distância da distribuição de temas de cada ano para a de 2019 a 2023."""
    t = (
        base.consultar("""
        select d.tema, f.ano, count(*) as n
        from ouro.ponte_proposicao_tema
        join ouro.fato_proposicao as f using (id_proposicao)
        join ouro.dim_tema as d using (id_tema)
        where not d.volume_baixo
        group by all
    """)
        .pivot(index="tema", columns="ano", values="n")
        .fillna(0)
    )
    referencia = t[[a for a in t.columns if a <= 2023]].sum(axis=1)
    return [
        {"ano": int(a), "psi": round(i := psi(referencia, t[a]), 4), "faixa": faixa(i)}
        for a in t.columns
        if a > 2023
    ]


def montar(base: Base, resultados: Path) -> dict:
    medidas = json.loads(Path(resultados).read_text(encoding="utf-8"))
    modelo = medidas["metricas"]["tfidf_linear"]
    return {
        "resumo": resumo(base),
        "volume": volume_mensal(base),
        "temas_por_ano": temas_por_ano(base),
        "chance_de_virar_lei": chance_de_virar_lei(base),
        "coortes": _linhas(
            base.consultar("select * from marts.mart_coorte_desfecho order by ano, prazo_em_anos")
        ),
        "partidos": _linhas(
            base.consultar("select * from marts.mart_partido_votacao order by partido, ano")
        ),
        "foco": _linhas(
            base.consultar("""
                select partido, tema, proposicoes, indice_de_foco
                from marts.mart_partido_tema where ordem <= 6 order by partido, ordem
            """)
        ),
        "deriva": deriva_dos_temas(base),
        "modelo": {
            "ano_de_teste": medidas["ano_de_teste"],
            "divisao": medidas["divisao"],
            "intervalo": modelo["intervalo"],
            "por_tema": [
                {k: _valor(t[k]) for k in ("rotulo", "apoio", "precisao", "revocacao", "f1")}
                for t in modelo["por_rotulo"]
                if t["apoio"] > 0
            ],
            "linhas_de_base": {
                n: medidas["metricas"][n]["intervalo"]["micro_f1"]
                for n in ("sempre_os_frequentes", "por_palavra_chave", "tfidf_linear")
            },
            "ano_a_ano": medidas["ano_a_ano"],
            "curva_de_aprendizado": medidas["curva_de_aprendizado"],
        },
    }


def gravar(dados: dict, destino: Path) -> Path:
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    # `allow_nan=False` faz a gravação falhar em vez de gerar um JSON que o
    # navegador não consegue ler.
    destino.write_text(
        json.dumps(dados, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    return destino
