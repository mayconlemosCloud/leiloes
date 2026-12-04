// mesmos casos de apps/limite/tests/test_calculo.py
import assert from 'node:assert/strict';
import test from 'node:test';

import { avaliar, faixa, limite, totalPago } from './limite.js';

test('limite só FIPE e taxa', () => {
  assert.equal(limite(72300, 1500), 67428.57);
  assert.equal(limite(null, 1500), null);
  assert.equal(limite(0), null);
  assert.equal(limite(1000, 5000), 0);
});

test('no limite o total pago bate na FIPE', () => {
  assert.ok(Math.abs(totalPago(limite(72300, 1500), 1500) - 72300) <= 0.01);
});

test('total pago = lance + 5% + taxa', () => {
  assert.equal(totalPago(48000, 1500), 51900);
});

test('faixas', () => {
  assert.equal(faixa(70, 100), 'otimo');
  assert.equal(faixa(70.01, 100), 'bom');
  assert.equal(faixa(85, 100), 'bom');
  assert.equal(faixa(100, 100), 'apertado');
  assert.equal(faixa(100.01, 100), 'passou');
  assert.equal(faixa(null, 100), null);
  assert.equal(faixa(50, null), null);
});

test('card e margem pessoal', () => {
  const r = avaliar(72300, 1500, 48000);
  assert.deepEqual([r.limite, r.limitePessoal, r.faixa, r.totalPago], [67428.57, 67428.57, 'bom', 51900]);
  const m = avaliar(72300, 1500, 48000, 0.8);
  assert.deepEqual([m.limitePessoal, m.faixa], [53942.86, 'apertado']);
  assert.throws(() => avaliar(72300, 1500, null, 1.2));
});
