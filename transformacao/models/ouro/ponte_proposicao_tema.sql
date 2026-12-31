-- Uma proposição tem vários temas. O peso divide a proposição entre eles:
-- somar o peso devolve o total de proposições, somar linhas conta em dobro.
select
    t.id_proposicao,
    t.id_tema,
    1.0 / count(*) over (partition by t.id_proposicao) as peso
from {{ ref('prata_temas') }} as t
inner join {{ ref('fato_proposicao') }} using (id_proposicao)
