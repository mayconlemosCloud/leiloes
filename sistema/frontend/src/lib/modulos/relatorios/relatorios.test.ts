import { describe, expect, it } from 'vitest';
import casos from '../../../../../contrato/casos/situacao.json';
import { descrever, podePedir, type StatusRelatorio } from './estados.ts';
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
			titulo: 'Analisando',
			detalhe: 'Olhando a foto 7 de 15',
			progresso: 7 / 15
		});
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
	});
});
