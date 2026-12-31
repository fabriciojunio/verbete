-- Combinações de tipo de autor, partido e estado que aparecem na base.
select
    row_number() over (order by tipo_autor, partido, uf)::integer as id_autoria,
    tipo_autor,
    partido,
    uf,
    case
        when uf in ('AC', 'AP', 'AM', 'PA', 'RO', 'RR', 'TO') then 'Norte'
        when uf in ('AL', 'BA', 'CE', 'MA', 'PB', 'PE', 'PI', 'RN', 'SE') then 'Nordeste'
        when uf in ('DF', 'GO', 'MT', 'MS') then 'Centro-Oeste'
        when uf in ('ES', 'MG', 'RJ', 'SP') then 'Sudeste'
        when uf in ('PR', 'RS', 'SC') then 'Sul'
        else 'Não se aplica'
    end as regiao
from (select distinct tipo_autor, partido, uf from {{ ref('prata_autorias') }})
