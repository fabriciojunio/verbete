-- Até 0,1% de rejeição é ruído da origem. Acima disso a origem mudou de formato.
select
    (select count(*) from {{ ref('prata_rejeitadas') }}) as rejeitadas,
    (select count(*) from {{ ref('prata_entrada') }}) as total
where (select count(*) from {{ ref('prata_rejeitadas') }})
    > 0.001 * (select count(*) from {{ ref('prata_entrada') }})
