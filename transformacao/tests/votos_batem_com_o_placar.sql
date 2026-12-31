-- A soma por partido tem de reproduzir o placar oficial. Até 2% das votações
-- divergem na origem, porque o placar é corrigido depois e o arquivo de votos não.
with soma as (
    select id_votacao, sum(sim) as sim, sum(nao) as nao
    from {{ ref('prata_votos_por_partido') }}
    group by id_votacao
),

conferencia as (
    select
        count(*) as total,
        count(*) filter (where s.sim <> v.votos_sim or s.nao <> v.votos_nao) as divergentes
    from soma as s
    join {{ ref('prata_votacoes') }} as v using (id_votacao)
)

select * from conferencia where divergentes > 0.02 * total
