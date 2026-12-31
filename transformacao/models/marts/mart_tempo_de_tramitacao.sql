-- Uma linha por projeto, no formato que a análise de tempo pede: quantos dias foi
-- acompanhado e o que aconteceu no fim.
--
-- Projeto aberto é contado até a data da base, e não até o último andamento. Se
-- parasse no último andamento, projeto esquecido pareceria recém-chegado.
with base as (
    select max(atualizada_em) as hoje from {{ ref('prata_proposicoes') }}
),

-- Quem assina em primeiro lugar. É conhecido no dia zero, então pode separar
-- grupos sem usar informação do futuro (o regime de urgência não pode: ele é
-- concedido a quem já está perto de ser votado).
origem as (
    select id_proposicao, arg_min(tipo_autor, ordem) as autor
    from {{ ref('prata_autorias') }}
    group by id_proposicao
)

select
    f.id_proposicao, f.tipo, f.ano, o.autor,
    case
        when s.desfecho = 'virou lei' then 'virou lei'
        when s.encerrada or s.desfecho = 'apensada a outra' then 'outro fim'
        when s.desfecho = 'não informado' then 'perdido de vista'
        else 'aberto'
    end as resultado,
    case
        when s.encerrada or s.desfecho in ('apensada a outra', 'virou lei', 'não informado')
            then f.dias_observados
        else date_diff('day', p.apresentada_em, b.hoje)
    end as dias
from {{ ref('fato_proposicao') }} as f
join {{ ref('prata_proposicoes') }} as p using (id_proposicao)
join {{ ref('dim_situacao') }} as s on s.id_situacao = f.id_situacao
left join origem as o using (id_proposicao)
cross join base as b
where f.tipo in ('PL', 'PLP')
