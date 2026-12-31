-- Volume por tema e mês, com média móvel, variação anual e posição no mês.
-- O calendário completo entra antes da contagem: mês sem proposição é zero, e
-- sem isso a média móvel de 12 linhas juntaria mais de 12 meses.
with meses as (
    select distinct ano_mes, ano, mes from {{ ref('dim_tempo') }}
    where data <= (select max(data) from {{ ref('fato_proposicao') }} join {{ ref('dim_tempo') }} using (id_tempo))
),

contagem as (
    select pt.id_tema, d.ano_mes, count(*) as proposicoes, sum(pt.peso) as proposicoes_ponderadas
    from {{ ref('ponte_proposicao_tema') }} as pt
    join {{ ref('fato_proposicao') }} as f using (id_proposicao)
    join {{ ref('dim_tempo') }} as d using (id_tempo)
    group by pt.id_tema, d.ano_mes
),

completo as (
    select
        t.id_tema, t.tema, m.ano_mes, m.ano, m.mes,
        coalesce(c.proposicoes, 0) as proposicoes,
        coalesce(c.proposicoes_ponderadas, 0) as proposicoes_ponderadas
    from {{ ref('dim_tema') }} as t
    cross join meses as m
    left join contagem as c using (id_tema, ano_mes)
)

select
    *,
    case when row_number() over por_tema >= 12
        then avg(proposicoes) over (por_tema rows between 11 preceding and current row)
    end as media_movel_12m,
    proposicoes - lag(proposicoes, 12) over por_tema as variacao_em_12m,
    rank() over (partition by ano_mes order by proposicoes desc) as posicao_no_mes
from completo
window por_tema as (partition by id_tema order by ano_mes)
