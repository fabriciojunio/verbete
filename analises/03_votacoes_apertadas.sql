-- Pergunta: em que votações poucos votos mudaram o resultado?
select v.votada_em, v.votos_sim, v.votos_nao, v.aprovada,
       abs(v.votos_sim - v.votos_nao) as diferenca,
       count(*) filter (where f.coesao < 0.5) as bancadas_divididas,
       left(v.descricao, 110) as descricao
from prata.prata_votacoes as v
join ouro.fato_voto_partido as f using (id_votacao)
where v.votos_sim + v.votos_nao >= 257  -- maioria absoluta votando
group by v.id_votacao, v.votada_em, v.votos_sim, v.votos_nao, v.aprovada, v.descricao
order by diferenca, v.votada_em
limit 10;
