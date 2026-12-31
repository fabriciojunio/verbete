-- Pergunta: que pares de partidos votam do mesmo jeito com mais frequência?
-- Cada bancada vale o lado da maioria dela. Empate interno fica de fora.
with lado as (
    select f.id_votacao, f.partido, f.sim > f.nao as sim
    from ouro.fato_voto_partido as f
    join ouro.dim_tempo as d using (id_tempo)
    where d.legislatura = 57 and f.validos >= 5 and f.sim <> f.nao
)

select a.partido as partido_a, b.partido as partido_b,
       count(*) as votacoes,
       round(100.0 * avg((a.sim = b.sim)::int), 1) as iguais_pct
from lado as a
join lado as b on a.id_votacao = b.id_votacao and a.partido < b.partido
group by a.partido, b.partido
having count(*) >= 100
order by iguais_pct desc, votacoes desc
limit 15;
