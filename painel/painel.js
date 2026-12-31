import { barras, criar, decimal, esconderDica, halteres, inteiro, linhas, mapa, moldura, porcento } from './graficos.js';

const $ = (id) => document.getElementById(id);
const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
const mesPorExtenso = (m) => `${MESES[Number(m.slice(5)) - 1]} de ${m.slice(0, 4)}`;
const NOMES_DOS_AUTORES = { deputado: 'Deputados', senado: 'Senado', executivo: 'Executivo' };
const ULTIMO_MARCO = 73;

const mediaMovel = (v, janela) => v.map((_, i) =>
  i + 1 < janela ? null : v.slice(i + 1 - janela, i + 1).reduce((a, b) => a + b, 0) / janela);

function abertura(d) {
  const { deputado, executivo } = d.chance_de_virar_lei.autores;
  $('destaque').textContent = decimal(deputado.valores.at(-1) * 100, 1);
  $('destaque-nota').textContent = `Quando quem propõe é o governo federal, são ${decimal(executivo.valores.at(-1) * 100, 0)} de cada 100.`;
  const totais = [
    ['Projetos e propostas', inteiro(d.resumo.proposicoes)],
    ['Votações nominais', inteiro(d.resumo.votacoes)],
    ['Votos somados', inteiro(d.resumo.votos)],
    ['F1 do modelo', decimal(d.modelo.intervalo.micro_f1.valor)],
  ];
  $('totais').replaceChildren(...totais.map(([n, v]) => criar('div', {}, criar('dt', {}, n), criar('dd', {}, v))));
  $('base-de').textContent = d.resumo.base_de.split('-').reverse().join('/');
}

function volume(d, tema) {
  const { meses, total, temas } = d.volume;
  const valores = tema ? temas[tema] : total;
  const media = mediaMovel(valores, 12);
  const series = [
    { nome: 'No mês', classe: 'sq', valores },
    { nome: 'Média de 12 meses', classe: 's1', valores: media, nomeNoFim: 'Média' },
  ];
  const corpo = moldura($('g-volume'), {
    titulo: tema ? `${tema}: propostas por mês` : 'Propostas apresentadas por mês',
    sub: 'Janeiro para no recesso. Os picos de dezembro de 2025 e de julho de 2026 vêm, em boa parte, de lotes de dois gabinetes.',
    series,
    colunas: ['Mês', 'No mês', 'Média de 12 meses'],
    linhas: meses.map((m, i) => [mesPorExtenso(m), inteiro(valores[i]), media[i] === null ? null : decimal(media[i], 1)]),
  });
  linhas(corpo, {
    rotulo: 'Propostas por mês', x: meses, series, margemFim: 64,
    formato: (v, exato) => (exato && v % 1 ? decimal(v, 1) : inteiro(v)),
    formatoX: (m, inteiroPorExtenso) => (inteiroPorExtenso ? mesPorExtenso(m) : m.slice(0, 4)),
    marcasX: meses.flatMap((m, i) => (m.endsWith('-01') ? [i] : [])),
  });
}

function temasPorAno(d) {
  const partes = new Map(d.temas_por_ano.map((l) => [`${l.tema}|${l.ano}`, l]));
  const anos = [...new Set(d.temas_por_ano.map((l) => l.ano))].sort();
  const soma = (t) => anos.reduce((s, a) => s + (partes.get(`${t}|${a}`)?.n ?? 0), 0);
  const nomes = [...new Set(d.temas_por_ano.map((l) => l.tema))].sort((a, b) => soma(b) - soma(a)).slice(0, 18);
  const parte = (t, a) => partes.get(`${t}|${a}`)?.parte ?? 0;
  const corpo = moldura($('g-temas'), {
    titulo: 'Quanto cada tema ocupa da pauta, por ano',
    sub: 'Os 18 temas com mais propostas. Quanto mais forte o verde, maior a parte do ano.',
    colunas: ['Tema', ...anos],
    linhas: nomes.map((t) => [t, ...anos.map((a) => porcento(parte(t, a), 1))]),
  });
  mapa(corpo, {
    rotulo: 'Parte de cada tema por ano', linhas: nomes, colunas: anos, valor: parte,
    formato: (v) => porcento(v, 1), cortes: [0.015, 0.03, 0.05, 0.08, 0.12],
    detalhe: (t, a) => [{ valor: inteiro(partes.get(`${t}|${a}`)?.n ?? 0), nome: 'propostas' }],
  });
}

function chance(d) {
  const { dias, autores } = d.chance_de_virar_lei;
  const series = Object.entries(autores).map(([autor, c], i) => ({
    nome: `${NOMES_DOS_AUTORES[autor]} (${inteiro(c.projetos)} projetos)`,
    nomeNoFim: NOMES_DOS_AUTORES[autor], classe: `s${i + 1}`, valores: c.valores,
  }));
  const anos = (x) => `${decimal(x / 365, 1)} anos`;
  const corpo = moldura($('g-chance'), {
    titulo: 'Chance de virar lei, por quem propôs',
    sub: 'Do Senado, só chegam à Câmara os projetos que ele já aprovou.',
    series, colunas: ['Tempo', ...series.map((s) => s.nomeNoFim)],
    linhas: dias.flatMap((x, i) => (i % 6 ? [] : [[anos(x), ...series.map((s) => porcento(s.valores[i], 1))]])),
  });
  linhas(corpo, {
    rotulo: 'Chance de virar lei', x: dias, series, altura: 300,
    formato: (v, exato) => porcento(v, exato ? 1 : 0),
    formatoX: (x, longo) => (longo ? anos(x) : `${Math.round(x / 365)}`),
    marcasX: [0, 12, 24, 37, 49, 61, ULTIMO_MARCO - 1].map((i) => Math.min(i, dias.length - 1)),
  });
}

function coorte(d) {
  const prazo = 2;
  const itens = d.coortes.filter((c) => c.prazo_em_anos === prazo)
    .map((c) => ({ nome: `${c.ano}`, valor: c.taxa, ...c }));
  const corpo = moldura($('g-coorte'), {
    titulo: 'Projetos que viraram lei em até dois anos, por ano de apresentação',
    sub: 'Cada ano é comparado com a mesma idade. Só entram anos que já completaram o prazo.',
    colunas: ['Ano', 'Prazo em anos', 'Projetos', 'Viraram lei', 'Taxa'],
    linhas: d.coortes.map((c) => [c.ano, c.prazo_em_anos, inteiro(c.projetos), c.viraram_lei, porcento(c.taxa, 2)]),
  });
  barras(corpo, {
    rotulo: 'Taxa em dois anos', itens, formato: (v) => porcento(v, 2),
    detalhe: (i) => [{ valor: inteiro(i.viraram_lei), nome: `de ${inteiro(i.projetos)} projetos` }],
  });
}

function votos(d, anoA, anoB) {
  const de = (ano) => new Map(d.partidos.filter((p) => p.ano === ano).map((p) => [p.partido, p]));
  const [a, b] = [de(anoA), de(anoB)];
  const comuns = [...a.keys()].filter((p) => b.has(p));
  const desenho = (alvo, campo, titulo, sub) => {
    const itens = comuns.map((p) => ({ nome: p, a: a.get(p)[campo], b: b.get(p)[campo] }))
      .filter((i) => i.a !== null && i.b !== null).sort((x, y) => y.b - x.b);
    const nomes = [`${anoA}`, `${anoB}`];
    const corpo = moldura($(alvo), {
      titulo, sub,
      series: [{ nome: nomes[0], classe: 's2', bola: true }, { nome: nomes[1], classe: 's1', bola: true }],
      colunas: ['Partido', ...nomes], linhas: itens.map((i) => [i.nome, porcento(i.a, 1), porcento(i.b, 1)]),
    });
    if (itens.length) halteres(corpo, { rotulo: titulo, itens, nomes, formato: (v) => porcento(v) });
    else corpo.append(criar('p', { class: 'sub' }, 'Nenhum partido tem votos suficientes nos dois anos. Escolha outro par.'));
  };
  desenho('g-governo', 'alinhamento_ao_governo', 'Votos iguais à orientação do governo', 'Só votações em que o governo pediu "sim" ou "não".');
  desenho('g-coesao', 'coesao_media', 'União da bancada', '100% é bancada unânime; 0% é bancada dividida ao meio.');
}

function foco(d, partido) {
  const itens = d.foco.filter((f) => f.partido === partido).map((f) => ({ nome: f.tema, valor: f.indice_de_foco, n: f.proposicoes }));
  const vezes = (v) => `${decimal(v, 1)}x`;
  const corpo = moldura($('g-foco'), {
    titulo: `${partido}: temas em que mais se concentra`,
    sub: '1x é a média da Câmara. Só entram temas com 10 projetos ou mais do partido.',
    colunas: ['Tema', 'Vezes a média', 'Projetos'], linhas: itens.map((i) => [i.nome, vezes(i.valor), decimal(i.n, 1)]),
  });
  barras(corpo, {
    rotulo: `Foco do ${partido}`, itens, formato: vezes, referencia: { valor: 1, nome: 'média 1x' },
    detalhe: (i) => [{ valor: inteiro(i.n), nome: 'projetos, já divididos entre autores' }],
  });
}

function modelo(d) {
  const m = d.modelo;
  const nomes = { sempre_os_frequentes: 'Chutar os mais comuns', por_palavra_chave: 'Procurar a palavra', tfidf_linear: 'Modelo treinado' };
  const base = Object.entries(m.linhas_de_base).map(([k, v]) => ({ nome: nomes[k], valor: v.valor, ...v, classe: k === 'tfidf_linear' ? 's1' : 'sq' }));
  barras(moldura($('g-base'), {
    titulo: `O modelo contra dois jeitos sem treino, em ${m.ano_de_teste}`,
    sub: `F1 em ${inteiro(m.divisao.teste)} propostas que ele nunca viu.`,
    colunas: ['Método', 'F1', 'Intervalo de 95%'], linhas: base.map((i) => [i.nome, decimal(i.valor, 3), `${decimal(i.de, 3)} a ${decimal(i.ate, 3)}`]),
  }), { rotulo: 'F1 por método', itens: base, formato: (v) => decimal(v), detalhe: (i) => [{ valor: `${decimal(i.de, 3)} a ${decimal(i.ate, 3)}`, nome: 'intervalo de 95%' }] });

  const comFaixa = (lista, titulo, alvo, sub, x, rotuloX, colunaX) => {
    const series = [['micro_f1', 'Todos os temas juntos', 's1'], ['macro_f1', 'Média entre temas', 's2']].map(([k, nome, classe]) => ({
      nome, classe, nomeNoFim: k === 'micro_f1' ? 'Juntos' : 'Média',
      valores: lista.map((l) => l[k].valor), baixo: lista.map((l) => l[k].de), alto: lista.map((l) => l[k].ate) }));
    linhas(moldura($(alvo), { titulo, sub, series, colunas: [colunaX, ...series.map((s) => s.nome)],
      linhas: lista.map((l, i) => [rotuloX(x[i]), ...series.map((s) => `${decimal(s.valores[i], 3)} (${decimal(s.baixo[i], 3)} a ${decimal(s.alto[i], 3)})`)]) }),
    { rotulo: titulo, x, series, formato: (v, exato) => decimal(v, exato ? 3 : 1), formatoX: rotuloX, teto: 0.8, margemFim: 70, altura: 240 });
  };
  comFaixa(m.ano_a_ano, 'O F1 se mantém de um ano para o outro', 'g-anos', 'Cada ano é medido por um modelo treinado só com o passado dele. A faixa é o intervalo de 95%.', m.ano_a_ano.map((a) => a.ano), String, 'Ano');
  comFaixa(m.curva_de_aprendizado, 'Mais propostas no treino ainda ajudam', 'g-aprendizado', 'A curva não ficou plana: há ganho para buscar em anos anteriores a 2019.', m.curva_de_aprendizado.map((c) => c.treino), inteiro, 'Propostas no treino');

  const temas = m.por_tema.map((t) => ({ nome: t.rotulo, valor: t.f1, ...t })).sort((a, b) => b.f1 - a.f1);
  barras(moldura($('g-f1'), {
    titulo: 'F1 de cada tema',
    sub: 'Os dois temas no zero têm menos de 10 casos no ano de teste.',
    colunas: ['Tema', 'F1', 'Precisão', 'Revocação', 'Casos'],
    linhas: temas.map((t) => [t.rotulo, decimal(t.f1), decimal(t.precisao), decimal(t.revocacao), inteiro(t.apoio)]),
  }), { rotulo: 'F1 por tema', itens: temas, formato: (v) => decimal(v),
    detalhe: (t) => [{ valor: decimal(t.precisao), nome: 'precisão' }, { valor: decimal(t.revocacao), nome: 'revocação' }, { valor: inteiro(t.apoio), nome: 'casos' }] });
}

function preencher(select, opcoes, escolhida) {
  select.replaceChildren(...opcoes.map(([valor, nome]) => criar('option', { value: valor }, nome)));
  select.value = escolhida;
}

function iniciar(d) {
  abertura(d);
  preencher($('tema'), [['', 'Todos os temas'], ...Object.keys(d.volume.temas).map((t) => [t, t])], '');
  const anos = [...new Set(d.partidos.map((p) => p.ano))].sort();
  preencher($('ano-a'), anos.map((a) => [a, a]), '2022');
  preencher($('ano-b'), anos.map((a) => [a, a]), '2023');
  const partidos = [...new Set(d.foco.map((f) => f.partido))].sort((a, b) => a.localeCompare(b));
  preencher($('partido'), partidos.map((p) => [p, p]), partidos.includes('PSB') ? 'PSB' : partidos[0]);
  $('deriva').textContent = `A pauta mudou pouco desde o treino: o índice de estabilidade dos temas foi ${d.deriva.map((x) => `${decimal(x.psi)} em ${x.ano}`).join(', ')}. Abaixo de 0,10 a leitura usual é "estável".`;

  const desenhos = {
    tema: () => volume(d, $('tema').value),
    votos: () => votos(d, Number($('ano-a').value), Number($('ano-b').value)),
    foco: () => foco(d, $('partido').value),
  };
  $('tema').addEventListener('change', desenhos.tema);
  $('ano-a').addEventListener('change', desenhos.votos);
  $('ano-b').addEventListener('change', desenhos.votos);
  $('partido').addEventListener('change', desenhos.foco);

  $('aviso').remove();
  for (const s of document.querySelectorAll('main > section')) s.hidden = false;
  const tudo = () => {
    esconderDica();
    desenhos.tema(); temasPorAno(d); chance(d); coorte(d); desenhos.votos(); desenhos.foco(); modelo(d);
  };
  tudo();
  let largura = innerWidth;
  let espera;
  addEventListener('resize', () => {
    // No celular a barra do navegador muda a altura a cada rolagem. Só a largura
    // exige redesenhar, e redesenhar fecharia as tabelas abertas.
    if (innerWidth === largura) return;
    largura = innerWidth;
    clearTimeout(espera);
    espera = setTimeout(tudo, 150);
  });
}

try {
  const resposta = await fetch('dados.json');
  if (!resposta.ok) throw new Error(`resposta ${resposta.status}`);
  iniciar(await resposta.json());
} catch (erro) {
  console.error(erro);
  $('aviso').textContent = 'Os dados não carregaram. Recarregue a página para tentar de novo.';
}
