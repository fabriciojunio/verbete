-- Pergunta: o que separa os projetos de deputado que viraram lei dos demais?
-- É associação, não causa: urgência é dada a quem já está perto de ser votado.
with projeto as (
    select f.*, s.desfecho = 'virou lei' as virou_lei,
           case when f.qtd_partidos >= 3 then '3 partidos ou mais'
                when f.qtd_partidos = 2 then '2 partidos'
                else '1 partido' end as apoio
    from ouro.fato_proposicao as f
    join ouro.dim_situacao as s using (id_situacao)
    join marts.mart_tempo_de_tramitacao as t using (id_proposicao)
    where t.autor = 'deputado' and f.ano <= 2023
)

select coalesce(apoio, 'todos') as apoio,
       coalesce(regime, 'todos') as regime,
       count(*) as projetos,
       count(*) filter (where virou_lei) as viraram_lei,
       round(100.0 * avg(virou_lei::int), 2) as taxa_pct,
       round(median(dias_observados) filter (where virou_lei)) as mediana_de_dias
from projeto
group by grouping sets ((apoio), (regime), ())
order by grouping(apoio), grouping(regime), projetos desc;
