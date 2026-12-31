-- Quanto cada turma de projetos virou lei, comparando turmas de idades iguais.
-- A taxa simples engana: projeto de 2019 teve sete anos para virar lei e o de
-- 2026 teve meses. Aqui cada turma só aparece nos prazos que ela já completou.
with projetos as (
    select
        f.id_proposicao, f.ano, d.data as apresentada_em, f.dias_observados,
        s.desfecho = 'virou lei' as virou_lei
    from {{ ref('fato_proposicao') }} as f
    join {{ ref('dim_tempo') }} as d using (id_tempo)
    join {{ ref('dim_situacao') }} as s using (id_situacao)
    where f.tipo in ('PL', 'PLP')
),

corte as (select max(apresentada_em) as hoje from projetos),

prazos as (select unnest([1, 2, 3, 4, 5, 6, 7]) as anos)

select
    p.ano,
    z.anos as prazo_em_anos,
    count(*) as projetos,
    count(*) filter (where p.virou_lei and p.dias_observados <= z.anos * 365) as viraram_lei,
    count(*) filter (where p.virou_lei and p.dias_observados <= z.anos * 365)
        / count(*)::double as taxa
from projetos as p
cross join prazos as z
cross join corte as c
where make_date(p.ano, 12, 31) + to_days(z.anos * 365) <= c.hoje
group by p.ano, z.anos
