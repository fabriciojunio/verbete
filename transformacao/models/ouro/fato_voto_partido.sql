-- Grão: um partido em uma votação nominal do Plenário.
select
    p.id_votacao,
    strftime(v.votada_em, '%Y%m%d')::integer as id_tempo,
    p.partido,
    p.sim, p.nao, p.obstrucao, p.outros,
    p.sim + p.nao as validos,
    v.aprovada,
    g.orientacao as orientacao_do_governo,
    -- Índice de Rice: 1 é bancada unânime, 0 é bancada rachada ao meio.
    abs(p.sim - p.nao) / nullif(p.sim + p.nao, 0)::double as coesao
from {{ ref('prata_votos_por_partido') }} as p
inner join {{ ref('prata_votacoes') }} as v using (id_votacao)
left join {{ ref('prata_orientacao_do_governo') }} as g using (id_votacao)
