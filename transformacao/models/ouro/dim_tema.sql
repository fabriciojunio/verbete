-- A taxonomia oficial, com o volume que decide se o tema pode ser modelado.
select
    id_tema,
    any_value(tema) as tema,
    count(*)::integer as proposicoes,
    count(*) < 100 as volume_baixo
from {{ ref('prata_temas') }}
group by id_tema
