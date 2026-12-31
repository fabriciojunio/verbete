-- Projeto que virou lei em 2 anos também virou em 3: a taxa acumulada não cai.
select *
from (
    select
        ano, prazo_em_anos, taxa,
        lag(taxa) over (partition by ano order by prazo_em_anos) as anterior
    from {{ ref('mart_coorte_desfecho') }}
)
where taxa < anterior
