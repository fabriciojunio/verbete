-- Votações nominais do Plenário. Votação simbólica não registra voto e não serve
-- para medir partido nenhum.
select
    v.id as id_votacao,
    try_cast(v.data as date) as votada_em,
    v.aprovacao = '1' as aprovada,
    try_cast(v.votosSim as integer) as votos_sim,
    try_cast(v.votosNao as integer) as votos_nao,
    try_cast(v.votosOutros as integer) as votos_outros,
    trim(v.descricao) as descricao
from {{ bronze('votacoes') }} as v
where v.siglaOrgao = 'PLEN'
  and try_cast(v.data as date) is not null
  and try_cast(v.votosSim as integer) + try_cast(v.votosNao as integer) > 0
