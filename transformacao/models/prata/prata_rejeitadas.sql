-- O que ficou de fora, e por quê. Linha perdida sem registro vira diferença de
-- total que ninguém explica meses depois.
select id_proposicao, tipo, numero, ano, motivo_da_rejeicao
from {{ ref('prata_entrada') }}
where motivo_da_rejeicao is not null
