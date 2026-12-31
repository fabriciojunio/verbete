-- Grão: uma linha por proposição.
with temas as (
    select id_proposicao, count(*)::tinyint as qtd_temas
    from {{ ref('prata_temas') }}
    group by id_proposicao
),

assinaturas as (
    select
        id_proposicao,
        count(*)::smallint as qtd_assinaturas,
        count(distinct partido) filter (where tipo_autor = 'deputado')::tinyint as qtd_partidos
    from {{ ref('prata_autorias') }}
    group by id_proposicao
)

select
    p.id_proposicao,
    strftime(p.apresentada_em, '%Y%m%d')::integer as id_tempo,
    coalesce(p.id_situacao, 0) as id_situacao,
    p.tipo,
    p.numero,
    p.ano,
    p.regime,
    coalesce(t.qtd_temas, 0) as qtd_temas,
    coalesce(a.qtd_assinaturas, 0) as qtd_assinaturas,
    coalesce(a.qtd_partidos, 0) as qtd_partidos,
    length(p.ementa) as tamanho_da_ementa,
    -- Dias entre a apresentação e o último andamento. Só é "tempo até o fim"
    -- quando a situação está encerrada; nas demais é tempo observado até agora.
    greatest(date_diff('day', p.apresentada_em, p.atualizada_em), 0) as dias_observados
from {{ ref('prata_proposicoes') }} as p
left join temas as t using (id_proposicao)
left join assinaturas as a using (id_proposicao)
-- Numeração herdada do Senado traz data antiga em ano novo. Ela fica na prata e
-- sai da análise por período, onde contaria no ano errado.
where p.apresentada_em >= make_date(p.ano, 1, 1)
