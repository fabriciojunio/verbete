-- Um dia por linha, do primeiro ao último ano com proposição.
with limites as (
    select
        date_trunc('year', min(apresentada_em))::date as inicio,
        (date_trunc('year', max(apresentada_em)) + interval 1 year - interval 1 day)::date as fim
    from {{ ref('prata_proposicoes') }}
    where apresentada_em >= make_date(ano, 1, 1)
)

select
    strftime(d, '%Y%m%d')::integer as id_tempo,
    d::date as data,
    year(d)::smallint as ano,
    quarter(d)::tinyint as trimestre,
    month(d)::tinyint as mes,
    strftime(d, '%Y-%m') as ano_mes,
    isodow(d)::tinyint as dia_da_semana,
    -- Posse em 1º de fevereiro: a legislatura não acompanha o ano civil.
    case when d < date '2019-02-01' then 55
         when d < date '2023-02-01' then 56
         when d < date '2027-02-01' then 57
         else 58 end::tinyint as legislatura,
    -- Recesso de 18 a 31 de julho e de 23 de dezembro a 1º de fevereiro (CF, art. 57).
    (strftime(d, '%m%d') between '0718' and '0731'
        or strftime(d, '%m%d') >= '1223'
        or strftime(d, '%m%d') <= '0201') as recesso
from limites, generate_series(inicio, fim, interval 1 day) as s(d)
