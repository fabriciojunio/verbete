-- Uma linha por proposição pronta para uso.
select * exclude (motivo_da_rejeicao)
from {{ ref('prata_entrada') }}
where motivo_da_rejeicao is null
