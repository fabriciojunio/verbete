-- Os temas que a indexação da Câmara deu a cada proposição.
-- O arquivo identifica a proposição pelo endereço na API; o id é o final dele.
select distinct
    try_cast(regexp_extract(t.uriProposicao, '(\d+)$', 1) as integer) as id_proposicao,
    try_cast(t.codTema as smallint) as id_tema,
    trim(t.tema) as tema
from {{ bronze('proposicoesTemas') }} as t
inner join {{ ref('prata_proposicoes') }} as p
    on p.id_proposicao = try_cast(regexp_extract(t.uriProposicao, '(\d+)$', 1) as integer)
