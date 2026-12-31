-- Cada proposição vale 1, por mais temas ou assinaturas que tenha.
select 'tema' as ponte, id_proposicao, sum(peso) as soma
from {{ ref('ponte_proposicao_tema') }}
group by id_proposicao
having abs(sum(peso) - 1) > 1e-9

union all

select 'autoria', id_proposicao, sum(peso)
from {{ ref('ponte_proposicao_autoria') }}
group by id_proposicao
having abs(sum(peso) - 1) > 1e-9
