-- Pergunta: quanto da pauta é ementa repetida, palavra por palavra?
-- Serve também de alerta para o modelo: repetição entre treino e teste é
-- vazamento, e é por isso que a divisão do treino é por ano.
with limpa as (
    select id_proposicao, ano,
           regexp_replace(lower(strip_accents(ementa)), '[^a-z0-9]+', ' ', 'g') as texto
    from prata.prata_proposicoes
    join ouro.fato_proposicao using (id_proposicao, ano)
),

marcada as (
    select *, count(*) over (partition by texto) as copias,
           min(ano) over (partition by texto) as primeiro_ano
    from limpa
)

select ano, count(*) as proposicoes,
       count(*) filter (where copias > 1) as com_copia,
       round(100.0 * avg((copias > 1)::int), 2) as com_copia_pct,
       count(*) filter (where primeiro_ano < ano) as copia_de_ano_anterior
from marcada
group by ano
order by ano;
