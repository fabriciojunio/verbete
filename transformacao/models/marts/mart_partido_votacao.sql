-- Coesão e alinhamento ao governo, por partido e ano.
-- Só entra partido com 5 votos válidos na votação: com dois deputados, qualquer
-- divergência leva a coesão de 1 para 0.
select
    f.partido, d.ano,
    count(*) as votacoes,
    avg(f.coesao) as coesao_media,
    median(f.coesao) as coesao_mediana,
    count(*) filter (where f.orientacao_do_governo in ('sim', 'não')) as com_orientacao,
    sum(case f.orientacao_do_governo when 'sim' then f.sim when 'não' then f.nao end)
        / nullif(sum(f.validos) filter (where f.orientacao_do_governo in ('sim', 'não')), 0)::double
        as alinhamento_ao_governo
from {{ ref('fato_voto_partido') }} as f
join {{ ref('dim_tempo') }} as d using (id_tempo)
where f.validos >= 5
group by f.partido, d.ano
having count(*) >= 30
