-- Pergunta: os picos do gráfico mensal são da Câmara toda ou de poucos autores?
-- Lote é um dia em que o mesmo partido e estado assina 50 propostas ou mais como
-- primeiro autor. O dia de abertura do ano também tem fila, por isso fica marcado.
with por_autor as (
    select p.apresentada_em::date as dia, a.partido, a.uf, count(*) as propostas
    from prata.prata_autorias as a
    join prata.prata_proposicoes as p using (id_proposicao)
    join ouro.fato_proposicao using (id_proposicao)
    where a.ordem = 1 and a.tipo_autor = 'deputado'
    group by dia, a.partido, a.uf
),

com_total as (
    select *, sum(propostas) over (partition by dia) as total_do_dia
    from por_autor
)

select dia, partido, uf, propostas, total_do_dia,
       round(100.0 * propostas / total_do_dia, 1) as parte_do_dia_pct,
       month(dia) = 2 as abertura_do_ano
from com_total
where propostas >= 50
order by propostas desc;
