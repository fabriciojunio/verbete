-- Uma linha por proposição, com tipo certo e texto limpo.
with origem as (
    select * from {{ bronze('proposicoes') }}
    where siglaTipo in ({{ "'" ~ var('tipos') | join("','") ~ "'" }})
)

select
    try_cast(id as integer) as id_proposicao,
    siglaTipo as tipo,
    try_cast(numero as integer) as numero,
    try_cast(ano as smallint) as ano,
    try_cast(dataApresentacao as timestamp) as apresentada_em,
    nullif(trim(regexp_replace(ementa, '\s+', ' ', 'g')), '') as ementa,
    nullif(trim(regexp_replace(ementaDetalhada, '\s+', ' ', 'g')), '') as ementa_detalhada,
    nullif(trim(keywords), '') as palavras_da_indexacao,
    try_cast(ultimoStatus_idSituacao as integer) as id_situacao,
    nullif(trim(ultimoStatus_descricaoSituacao), '') as situacao,
    try_cast(ultimoStatus_dataHora as timestamp) as atualizada_em,
    nullif(trim(ultimoStatus_siglaOrgao), '') as orgao_atual,
    case
        when ultimoStatus_regime ilike 'urgência%' then 'urgência'
        when ultimoStatus_regime ilike 'prioridade%' then 'prioridade'
        when ultimoStatus_regime ilike 'especial%' then 'especial'
        when ultimoStatus_regime ilike 'ordinário%' then 'ordinário'
        else 'não informado'
    end as regime
from origem
