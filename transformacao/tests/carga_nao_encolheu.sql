-- Todo ano completo da série tem de ter volume plausível. Um arquivo truncado
-- pela metade passaria nos testes de chave e estragaria toda a comparação.
with por_ano as (
    select ano, count(*) as n from {{ ref('fato_proposicao') }} group by ano
),
mediana as (select median(n) as m from por_ano)

select ano, n, m
from por_ano, mediana
where n < 0.4 * m
