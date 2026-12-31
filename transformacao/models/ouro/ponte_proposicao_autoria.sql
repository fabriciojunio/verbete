-- Quem assinou cada proposição, com o mesmo cuidado de peso da ponte de temas.
select
    a.id_proposicao,
    d.id_autoria,
    count(*)::smallint as assinaturas,
    bool_or(a.proponente) as proponente,
    count(*) / sum(count(*)) over (partition by a.id_proposicao) as peso
from {{ ref('prata_autorias') }} as a
inner join {{ ref('fato_proposicao') }} using (id_proposicao)
inner join {{ ref('dim_autoria') }} as d using (tipo_autor, partido, uf)
group by a.id_proposicao, d.id_autoria
