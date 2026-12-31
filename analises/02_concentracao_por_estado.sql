-- Pergunta: a produção é concentrada em poucos estados, além do tamanho da bancada?
-- Usa o número oficial de cadeiras de cada estado para comparar por deputado.
with cadeiras(uf, vagas) as (
    values ('SP', 70), ('MG', 53), ('RJ', 46), ('BA', 39), ('RS', 31), ('PR', 30),
           ('PE', 25), ('CE', 22), ('MA', 18), ('GO', 17), ('PA', 17), ('SC', 16),
           ('PB', 12), ('ES', 10), ('PI', 10), ('AL', 9), ('AC', 8), ('AM', 8),
           ('AP', 8), ('DF', 8), ('MS', 8), ('MT', 8), ('RN', 8), ('RO', 8),
           ('RR', 8), ('SE', 8), ('TO', 8)
),

producao as (
    select a.uf, sum(p.peso) as projetos
    from ouro.ponte_proposicao_autoria as p
    join ouro.dim_autoria as a using (id_autoria)
    where a.tipo_autor = 'deputado'
    group by a.uf
)

select c.uf, c.vagas,
       round(coalesce(p.projetos, 0), 0)::int as projetos,
       round(coalesce(p.projetos, 0) / c.vagas, 1) as por_cadeira,
       round(100 * sum(coalesce(p.projetos, 0)) over (order by p.projetos desc nulls last, c.uf)
             / sum(p.projetos) over (), 1) as acumulado_pct
from cadeiras as c
left join producao as p using (uf)
order by p.projetos desc nulls last, c.uf;
