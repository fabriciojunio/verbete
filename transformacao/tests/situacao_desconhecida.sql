-- Avisa quando a Câmara cria uma situação que encerra a tramitação e que ainda
-- não está na tabela de referência. É aviso, não erro: a carga continua.
{{ config(severity='warn') }}

select id_situacao, situacao
from {{ ref('dim_situacao') }}
where desfecho = 'em tramitação'
  and regexp_matches(lower(situacao), 'finaliz|arquiv|vetad|retirad|transformad|prejudic|rejeit')
