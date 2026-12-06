import { describe, expect, it } from 'vitest';
import casos from '../../../../../contrato/casos/situacao.json';
import { descrever, ha, podePedir, type StatusRelatorio } from './estados.ts';
import { situacao, type Situacao } from './situacao.ts';

describe('situação na margem (mesmos casos do servidor)', () => {
	it.each(casos.casos)('lance $lance → $situacao', ({ lance, situacao: esperado }) => {
		expect(situacao(lance, casos.cortes)).toBe(esperado as Situacao);
	});
});

const base: StatusRelatorio = {
	lote_id: 1,
	estado: 'sem_relatorio',
	passo: 0,
	total: 0,
	agora: '',
	versao: 0,
	travado: false,
	ia: '',
	etapas: [],
	meu: false
};

describe('status do relatório', () => {
	it('mostra o que a IA está fazendo', () => {
		const d = descrever({
			...base,
			estado: 'gerando',
			passo: 7,
			total: 15,
			agora: 'Olhando a foto 7 de 15'
		});
		expect(d).toEqual({
			tom: 'marca',
			titulo: 'Gerando 7/15',
			detalhe: 'Olhando a foto 7 de 15',
			progresso: 7 / 15
		});
	});

	it('mostra o recebimento sem simular avanço enquanto aguarda a fila', () => {
		const d = descrever({ ...base, estado: 'na_fila', agora: 'Pedido recebido às 09:20' });
		expect(d.detalhe).toBe('Pedido recebido às 09:20');
		expect(d.progresso).toBeNull();
	});

	it('fila parada (ninguém pegou o pedido) fica vermelha e diz o que fazer', () => {
		const agora = 'Pedido às 09:51 e ninguém pegou em 6 min: a fila da IA parece desligada.';
		const d = descrever({ ...base, estado: 'na_fila', travado: true, agora });
		expect(d).toEqual({ tom: 'ruim', titulo: 'Fila parada', detalhe: agora, progresso: null });
	});

	it('IA sem notícia há muito tempo também avisa', () => {
		const d = descrever({ ...base, estado: 'gerando', passo: 3, total: 14, travado: true });
		expect(d.titulo).toBe('IA sem notícia');
		expect(d.tom).toBe('ruim');
	});

	it('conta o tempo desde o pedido', () => {
		const t0 = Date.parse('2026-12-06T12:00:00Z');
		expect(ha('2026-12-06T12:00:00Z', t0 + 40_000)).toBe('há 40 s');
		expect(ha('2026-12-06T12:00:00Z', t0 + 185_000)).toBe('há 3 min');
		expect(ha(null, t0)).toBe('');
	});

	it('falha mostra o motivo de verdade', () => {
		const motivo = 'Não deu para terminar: login do Claude Code vencido';
		expect(descrever({ ...base, estado: 'falhou', agora: motivo }).detalhe).toBe(motivo);
	});

	it('só deixa pedir quando não tem ou quando falhou', () => {
		expect(podePedir(undefined)).toBe(true);
		expect(podePedir(base)).toBe(true);
		expect(podePedir({ ...base, estado: 'falhou' })).toBe(true);
		expect(podePedir({ ...base, estado: 'gerando' })).toBe(false);
		expect(podePedir({ ...base, estado: 'pronto' })).toBe(false);
		// a IA parou no meio (sistema desligado): dá para pedir de novo
		expect(podePedir({ ...base, estado: 'gerando', travado: true })).toBe(true);
	});
});
