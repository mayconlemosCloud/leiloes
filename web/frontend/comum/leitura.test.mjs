// node --test frontend   (mesmos casos de painel/app/dominio/tela.py)
import assert from 'node:assert/strict';
import test from 'node:test';

import { conferir, interpretar, lotePeloTitulo, normalizaFase, semelhanca, valor } from './leitura.js';

test('valor: R$, RS e R5', () => {
  assert.equal(valor('Lance R$ 39.000,00'), 39000);
  assert.equal(valor('RS 1.500,50'), 1500.5);
  assert.equal(valor('R5 17.500,00'), 17500);
  assert.equal(valor('sem valor'), null);
  assert.equal(valor('R$ 1,00 e R$ 2,00'), 2);
});

test('fase normalizada', () => {
  assert.equal(normalizaFase('dou lhe  duas'), 'DOU-LHE DUAS');
  assert.equal(normalizaFase('EM PREGAO'), 'EM PREGÃO');
  assert.equal(normalizaFase(' aberto '), 'ABERTO');
});

test('lance inicial não vira lance', () => {
  const r = interpretar({ topo: 'Lote: Lance Atual:\n040 R$ 0,00 R$ 500,00', caixa: 'Confirme o Lance Inicial\nLance Inicial\nR$ 39.000,00', fase: 'EM PREGAO' });
  assert.equal(r.lote, 40);
  assert.equal(r.lance, null);
  assert.equal(r.inicial, 39000);
  assert.equal(r.fase, 'EM PREGÃO');
});

test('lance da caixa e hora', () => {
  const r = interpretar({ topo: 'Lote: 006', caixa: 'Último lance 14:02:33\nR$ 43.000,00', fase: 'DOU-LHE DUAS' });
  assert.deepEqual([r.lote, r.lance, r.horaLance], [6, 43000, '14:02:33']);
});

test('sem lance na caixa: usa o Lance Atual do topo, antes do Incr.', () => {
  const r = interpretar({ topo: 'Lote: 051 Lance Atual: R$ 24.000,00 Incr. Mínimo: R$ 500,00', caixa: '' });
  assert.equal(r.lance, 24000);
});

test('semelhança igual ao difflib', () => {
  assert.equal(semelhanca('abcd', 'bcde'), 0.75);   // difflib.SequenceMatcher(None,'abcd','bcde').ratio()
  assert.equal(semelhanca('', ''), 1);
});

test('conferir: lote que não existe tenta pelo título, nunca chuta', () => {
  const titulos = { 40: 'VW/VIRTUS CL AD', 41: 'FIAT/TORO FREEDOM AT' };
  assert.equal(conferir({ lote: 40, titulo: '' }, titulos).lote, 40);
  const r = conferir({ lote: 400, titulo: 'VW/VIRTUS CL AD, 18/19, PLACA' }, titulos);
  assert.deepEqual([r.lote, r.loteLido, r.peloTitulo], [40, 400, true]);
  assert.equal(conferir({ lote: 999, titulo: 'xx' }, titulos).lote, null);
  assert.equal(lotePeloTitulo('CARRO QUALQUER', titulos), null);
});
