import assert from 'node:assert/strict';
import test from 'node:test';

import { aplicarLeitura, montarCard, novoEstado } from './acompanhar.js';

const L = (lote, lance = null, extra = {}) => ({ lote, lance, inicial: null, fase: 'EM PREGÃO', ...extra });
const LOTES = { 40: { numero: 40, titulo: 'VW/VIRTUS CL AD', fipe: 73842, taxa: 2350, avisos: ['Documento: 40 dias úteis'] }, 41: { numero: 41, titulo: 'X', fipe: null, taxa: 0, avisos: [] } };

test('primeiro lote entra direto', () => {
  const e = aplicarLeitura(novoEstado(), L(40, 38000));
  assert.deepEqual([e.lote, e.lance], [40, 38000]);
});

test('troca de lote só com 2 leituras iguais seguidas', () => {
  let e = aplicarLeitura(novoEstado(), L(40, 38000));
  e = aplicarLeitura(e, L(41, 10000));
  assert.deepEqual([e.lote, e.lance], [40, 38000]);         // um erro do OCR não troca
  e = aplicarLeitura(e, L(41, 11000));
  assert.deepEqual([e.lote, e.lance], [41, 11000]);
});

test('leitura sem lote não apaga nada', () => {
  let e = aplicarLeitura(novoEstado(), L(40, 38000));
  e = aplicarLeitura(e, { lote: null });
  assert.deepEqual([e.lote, e.lance, e.falhas], [40, 38000, 1]);
});

test('lote digitado manda', () => {
  let e = { ...aplicarLeitura(novoEstado(), L(40)), lote: 41, manual: true };
  e = aplicarLeitura(e, L(40, 1));
  e = aplicarLeitura(e, L(40, 1));
  assert.equal(e.lote, 41);
});

test('card com limite, faixa e avisos', () => {
  const c = montarCard(aplicarLeitura(novoEstado(), L(40, 38000)), LOTES, null);
  assert.equal(c.limite, 68087.62);                          // (73842 − 2350) ÷ 1,05
  assert.equal(c.faixa, 'otimo');
  assert.equal(c.totalPago, 42250);
  assert.deepEqual(c.avisos, ['Documento: 40 dias úteis']);
});

test('sem lance: total pelo lance inicial', () => {
  const c = montarCard(aplicarLeitura(novoEstado(), L(40, null, { inicial: 39000 })), LOTES, null);
  assert.equal(c.faixa, null);
  assert.equal(c.totalPeloInicial, 43300);
});

test('lote fora do catálogo e sem FIPE', () => {
  assert.equal(montarCard({ ...novoEstado(), lote: 99 }, LOTES).desconhecido, true);
  assert.equal(montarCard(aplicarLeitura(novoEstado(), L(41, 5000)), LOTES).limite, null);
});
