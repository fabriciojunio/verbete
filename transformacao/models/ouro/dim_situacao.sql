-- As situações da Câmara reduzidas ao que interessa: em que deu.
-- Situação nova entra como "em tramitação" até alguém classificar; o teste
-- situacao_desconhecida avisa quando isso acontece.
select
    coalesce(p.id_situacao, 0) as id_situacao,
    coalesce(any_value(p.situacao), 'Não informada') as situacao,
    case when p.id_situacao is null then 'não informado'
         else coalesce(any_value(s.desfecho), 'em tramitação') end as desfecho,
    coalesce(any_value(s.encerrada), false) as encerrada
from {{ ref('prata_proposicoes') }} as p
left join {{ ref('situacoes') }} as s using (id_situacao)
group by p.id_situacao
