select 'coorte' as origem, taxa as valor
from {{ ref('mart_coorte_desfecho') }} where taxa not between 0 and 1
union all
select 'coesão', coesao_media
from {{ ref('mart_partido_votacao') }} where coesao_media not between 0 and 1
union all
select 'alinhamento', alinhamento_ao_governo
from {{ ref('mart_partido_votacao') }} where alinhamento_ao_governo not between 0 and 1
