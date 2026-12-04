import assert from 'node:assert/strict';
import test from 'node:test';

import { decidir, proximos } from './acompanhar.js';

const C = (lance, extra = {}) => ({ limitePessoal: 100000, fipe: 110000, lance, inicial: null, fase: 'EM PREGÃO', ...extra });

test('faixas: ótimo ≤70%, bom ≤85%, apertado ≤100%, passou', () => {
  assert.equal(decidir(C(70000)).k, 'vale');
  assert.equal(decidir(C(85000)).k, 'bom');
  assert.equal(decidir(C(100000)).k, 'limite');
  assert.equal(decidir(C(100001)).k, 'nao');
});

test('sem lance usa o inicial; sem nada mostra o limite', () => {
  assert.equal(decidir(C(null, { inicial: 50000 })).k, 'vale');
  assert.deepEqual([decidir(C(null)).k, decidir(C(null)).t], ['sem', 'LIMITE R$ 100.000']);
});

test('sem FIPE não inventa limite; vendido é encerrado', () => {
  assert.equal(decidir({ lance: 1000, fipe: null }).t, 'SEM LIMITE');
  assert.equal(decidir(C(90000, { fase: 'VENDIDO' })).k, 'fim');
});

test('próximos: inicial dentro do limite ou com estrela, depois do lote atual', () => {
  const lotes = {
    5: { numero: 5, fipe: 50000, taxa: 2350, lance_inicial: 10000 },
    6: { numero: 6, fipe: 50000, taxa: 2350, lance_inicial: 90000 },
    7: { numero: 7, fipe: 50000, taxa: 2350, lance_inicial: 20000 },
    8: { numero: 8, fipe: null, taxa: 2350, lance_inicial: 1000 },
  };
  assert.deepEqual(proximos(lotes, 5).map((l) => l.numero), [7]);
  assert.deepEqual(proximos(lotes, 5, new Set([6])).map((l) => l.numero), [6, 7]);
});
