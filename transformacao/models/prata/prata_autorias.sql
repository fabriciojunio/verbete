-- Quem propôs, sem guardar nome nem identificador da pessoa.
-- As análises usam tipo de autor, partido e estado. Nome não responde nenhuma
-- pergunta do projeto, então não entra (LGPD, art. 6º, III: necessidade).
with origem as (
    select
        try_cast(a.idProposicao as integer) as id_proposicao,
        trim(a.tipoAutor) as tipo_autor,
        upper(trim(a.siglaPartidoAutor)) as sigla_origem,
        nullif(upper(trim(a.siglaUFAutor)), '') as uf,
        a.proponente = '1' as proponente,
        try_cast(a.ordemAssinatura as integer) as ordem
    from {{ bronze('proposicoesAutores') }} as a
)

select
    o.id_proposicao,
    o.ordem,
    o.proponente,
    case
        when o.tipo_autor = 'Deputado(a)' then 'deputado'
        when o.tipo_autor = 'Órgão do Poder Executivo' then 'executivo'
        when o.tipo_autor = 'Órgão do Poder Legislativo' then 'senado'
        when o.tipo_autor ilike 'comissão%' then 'comissão'
        when o.tipo_autor = 'Órgão do Poder Judiciário' then 'judiciário'
        else 'outros'
    end as tipo_autor,
    coalesce(pt.sigla, nullif(o.sigla_origem, ''), 'SEM PARTIDO') as partido,
    coalesce(o.uf, 'NA') as uf
from origem as o
inner join {{ ref('prata_proposicoes') }} as p using (id_proposicao)
left join {{ ref('partidos') }} as pt using (sigla_origem)
