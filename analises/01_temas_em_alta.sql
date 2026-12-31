-- Pergunta: quais temas mais cresceram no último ano completo?
-- Compara os 12 meses mais recentes com os 12 anteriores, mês a mês fechado.
with limites as (
    select max(ano_mes) filter (where ano_mes < strftime((select max(atualizada_em) from prata.prata_proposicoes), '%Y-%m')) as ultimo
    from marts.mart_tema_mes
),

numerado as (
    select m.tema, m.proposicoes,
           dense_rank() over (order by m.ano_mes desc) as mes_atras
    from marts.mart_tema_mes as m
    cross join limites as l
    where m.ano_mes <= l.ultimo
),

somas as (
    select tema,
           sum(proposicoes) filter (where mes_atras between 1 and 12) as agora,
           sum(proposicoes) filter (where mes_atras between 13 and 24) as antes
    from numerado
    group by tema
)

select tema, antes, agora,
       round(100.0 * (agora - antes) / antes, 1) as variacao_pct,
       rank() over (order by (agora - antes) * 1.0 / antes desc) as posicao
from somas
where antes >= 50
order by posicao
limit 10;
