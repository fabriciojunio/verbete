-- Até 1% sem autoria é defeito conhecido da origem. Acima disso, a junção quebrou.
select count(*) filter (where qtd_assinaturas = 0) as sem_autoria, count(*) as total
from {{ ref('fato_proposicao') }}
having count(*) filter (where qtd_assinaturas = 0) > 0.01 * count(*)
