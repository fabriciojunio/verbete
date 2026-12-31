-- Como o governo orientou cada votação. Uma linha por votação.
select
    o.idVotacao as id_votacao,
    max(lower(trim(o.orientacao))) as orientacao
from {{ bronze('votacoesOrientacoes') }} as o
inner join {{ ref('prata_votacoes') }} as v on v.id_votacao = o.idVotacao
where trim(o.siglaBancada) in ('Governo', 'GOV.')
  and lower(trim(o.orientacao)) in ('sim', 'não', 'obstrução', 'liberado')
group by o.idVotacao
