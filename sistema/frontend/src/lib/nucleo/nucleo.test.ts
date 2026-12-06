import { describe, expect, it } from 'vitest';
import { porcento, reais, reaisComCentavos } from './dinheiro.ts';
import { resolverTema } from './tema.ts';
import { maisNovo } from './versao.ts';

// O Intl põe espaço não separável entre "R$" e o número.
const sem = (texto: string) => texto.replace(/\s/g, ' ');

describe('dinheiro', () => {
	it('formata como no placar, sem arredondar para cima', () => {
		expect(sem(reais(12800))).toBe('R$ 12.800');
		expect(sem(reais(14428.57))).toBe('R$ 14.428');
		expect(reais(null)).toBe('—');
	});

	it('mostra centavo quando importa', () => {
		expect(sem(reaisComCentavos(14428.57))).toBe('R$ 14.428,57');
	});

	it('porcentagem no jeito brasileiro', () => {
		expect(porcento(5)).toBe('5%');
		expect(porcento(2.5)).toBe('2,5%');
	});
});

describe('versão', () => {
	it('aceita só o que é mais novo', () => {
		expect(maisNovo(null, { versao: 1 })).toBe(true);
		expect(maisNovo({ versao: 3 }, { versao: 4 })).toBe(true);
		expect(maisNovo({ versao: 3 }, { versao: 3 })).toBe(false); // repetida
		expect(maisNovo({ versao: 3 }, { versao: 2 })).toBe(false); // atrasada
	});
});

describe('tema', () => {
	it('automático segue o celular; claro e escuro são fixos', () => {
		expect(resolverTema('automatico', true)).toBe('escuro');
		expect(resolverTema('automatico', false)).toBe('claro');
		expect(resolverTema('claro', true)).toBe('claro');
		expect(resolverTema('escuro', false)).toBe('escuro');
	});
});
