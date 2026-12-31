import assert from 'node:assert/strict';
import { test } from 'node:test';
import { decimal, escala, inteiro, marcas, porcento, semSobrepor } from './graficos.js';

test('escala leva as pontas às pontas', () => {
  const e = escala([0, 10], [100, 200]);
  assert.deepEqual([e(0), e(5), e(10)], [100, 150, 200]);
});

test('escala de valor único não divide por zero', () => {
  assert.equal(escala([3, 3], [0, 50])(3), 0);
});

test('marcas são redondas e cobrem o máximo', () => {
  for (const maximo of [0.0181, 0.42, 1, 7, 1470, 98_000]) {
    const m = marcas(maximo);
    assert.equal(m[0], 0);
    assert.ok(m.at(-1) >= maximo, `${maximo} ficou fora de ${m}`);
    assert.ok(m.length <= 7, `marcas demais para ${maximo}`);
  }
});

test('marcas de série vazia ainda formam um eixo', () => {
  assert.deepEqual(marcas(0), [0, 1]);
});

test('números saem no formato brasileiro', () => {
  assert.equal(inteiro(41394.4), '41.394');
  assert.equal(decimal(0.678, 2), '0,68');
  assert.equal(porcento(0.0232, 1), '2,3%');
});

test('marcas do eixo não se encostam em tela estreita', () => {
  const posicao = (i) => i * 20;
  const vistas = semSobrepor([0, 1, 2, 3, 4], posicao);
  assert.deepEqual(vistas, [0, 2, 4]);
  assert.deepEqual(semSobrepor([0, 1, 2], (i) => i * 50), [0, 1, 2]);
});
