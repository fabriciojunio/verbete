-- Votos somados por partido. O arquivo da Câmara traz nome, foto e identificador
-- de cada deputado; a soma por partido responde as perguntas do projeto e evita
-- carregar opinião política ligada a uma pessoa (LGPD, art. 5º, II).
with votos as (
    select
        v.idVotacao as id_votacao,
        upper(trim(v.deputado_siglaPartido)) as sigla_origem,
        lower(trim(v.voto)) as voto
    from {{ bronze('votacoesVotos') }} as v
)

select
    v.id_votacao,
    coalesce(pt.sigla, nullif(v.sigla_origem, ''), 'SEM PARTIDO') as partido,
    count(*) filter (where v.voto = 'sim') as sim,
    count(*) filter (where v.voto = 'não') as nao,
    count(*) filter (where v.voto = 'obstrução') as obstrucao,
    count(*) filter (where v.voto not in ('sim', 'não', 'obstrução')) as outros
from votos as v
inner join {{ ref('prata_votacoes') }} using (id_votacao)
left join {{ ref('partidos') }} as pt using (sigla_origem)
group by v.id_votacao, 2
