-- Em que cada partido concentra a produção, comparado com a Câmara inteira.
-- Índice 1 é a média; 2 quer dizer o dobro da participação média do tema.
with assinado as (
    select a.partido, t.id_tema, sum(pa.peso * t.peso) as proposicoes
    from {{ ref('ponte_proposicao_autoria') }} as pa
    join {{ ref('dim_autoria') }} as a using (id_autoria)
    join {{ ref('ponte_proposicao_tema') }} as t using (id_proposicao)
    where a.tipo_autor = 'deputado' and a.partido <> 'SEM PARTIDO'
    group by a.partido, t.id_tema
),

participacao as (
    select
        partido, id_tema, proposicoes,
        sum(proposicoes) over (partition by partido) as total_do_partido,
        proposicoes / sum(proposicoes) over (partition by partido) as parte_no_partido,
        sum(proposicoes) over (partition by id_tema) / sum(proposicoes) over () as parte_na_camara
    from assinado
)

select
    p.partido, d.tema, p.id_tema,
    round(p.proposicoes, 2) as proposicoes,
    round(p.total_do_partido, 1) as total_do_partido,
    p.parte_no_partido,
    p.parte_na_camara,
    p.parte_no_partido / p.parte_na_camara as indice_de_foco,
    row_number() over (partition by p.partido order by p.parte_no_partido / p.parte_na_camara desc) as ordem
from participacao as p
join {{ ref('dim_tema') }} as d using (id_tema)
-- Com menos de 200 projetos, um único autor muda o índice do partido inteiro.
-- Com menos de 10 no tema, o índice mede acaso: um projeto de tema raro bastava
-- para pôr "Ciências Exatas" no topo de cinco partidos.
where p.total_do_partido >= 200 and p.proposicoes >= 10
