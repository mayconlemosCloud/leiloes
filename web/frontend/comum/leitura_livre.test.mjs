// textos e posições reais devolvidos pelo PaddleOCR (PP-OCRv6) nos quadros da Freitas
import assert from 'node:assert/strict';
import test from 'node:test';

import { interpretarItens } from './leitura_livre.js';

const I = (texto, x0, y0, x1, y1) => ({ texto, conf: 1, x0, y0, x1, y1 });
const TOPO = (lote, atual) => [
  I('Lote:', 0.059, 0.129, 0.086, 0.150), I('Lance Atual:', 0.136, 0.129, 0.193, 0.149), I('Incr. Mínimo:', 0.287, 0.129, 0.348, 0.149),
  I('Comissão:', 0.429, 0.129, 0.477, 0.149), I('Despesas Operacionais:', 0.513, 0.131, 0.622, 0.150), I('Logística:', 0.738, 0.128, 0.785, 0.151),
  I(lote, 0.059, 0.154, 0.090, 0.185), I(atual, 0.135, 0.153, 0.191, 0.186), I('R$ 500,00', 0.286, 0.153, 0.359, 0.186), I('5%', 0.427, 0.153, 0.455, 0.186),
  I('R$ 2.350,00', 0.513, 0.154, 0.598, 0.186), I('R$ 0,00', 0.738, 0.153, 0.795, 0.186),
];

test('lance inicial (t2860): lote 40, inicial 39.000, sem lance', () => {
  const r = interpretarItens([...TOPO('040', 'R$ 0,00'), I('00:00', 0.690, 0.233, 0.738, 0.268), I('EM PREGAO', 0.810, 0.237, 0.899, 0.267),
    I('Confirme o Lance Inicial', 0.738, 0.313, 0.878, 0.340), I('Lance Inicial', 0.779, 0.339, 0.838, 0.361), I('R$ 39.000,00', 0.746, 0.364, 0.871, 0.403),
    I('VW/VIRTUS CL AD, 18/19, PLACA: Q-4, GASOL/ALC, BRANCA', 0.061, 0.836, 0.527, 0.863), I('INSCREVA-SE', 0.018, 0.936, 0.200, 0.978)]);
  assert.deepEqual([r.lote, r.lance, r.inicial, r.fase], [40, null, 39000, 'EM PREGÃO']);
  assert.match(r.titulo, /^VW\/VIRTUS/);
});

test('lance em andamento (t1214): lote 6, lance 43.000, dou-lhe duas, hora', () => {
  const r = interpretarItens([...TOPO('006', 'R$ 43.000,00'), I('DOU-LHE DUAS', 0.795, 0.232, 0.913, 0.268),
    I('Ga...83 - PIRACICABA /SP', 0.735, 0.313, 0.881, 0.340), I('30/11 10:17:16', 0.773, 0.339, 0.844, 0.361), I('R$ 43.000,00', 0.746, 0.364, 0.870, 0.403),
    I('CHEV/ONIX PLUS 10TAT LTZ, 21/22, PLACA: R_-3, GASOL/ALC, BRANCA', 0.061, 0.838, 0.594, 0.864)]);
  assert.deepEqual([r.lote, r.lance, r.inicial, r.fase, r.horaLance], [6, 43000, null, 'DOU-LHE DUAS', '10:17:16']);
});

test('sem lance nenhum: despesas e incremento não viram lance', () => {
  const r = interpretarItens([...TOPO('012', 'R$ 0,00'), I('EM PREGAO', 0.810, 0.237, 0.899, 0.267)]);
  assert.deepEqual([r.lote, r.lance, r.inicial], [12, null, null]);
});

test('"Lote: 036" num texto só e fase ausente', () => {
  const r = interpretarItens([I('Lote: 036', 0.05, 0.1, 0.2, 0.13), I('R$ 35.500,00', 0.7, 0.36, 0.87, 0.40)]);
  assert.deepEqual([r.lote, r.lance, r.fase], [36, 35500, '']);
});

test('quadro vazio', () => {
  assert.deepEqual(interpretarItens([]).lote, null);
});
