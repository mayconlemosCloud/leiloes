import { describe, expect, it } from 'vitest';
import { buscar } from './busca.ts';

const LOTES = [
	{ numero: 28, titulo: 'Honda PCX 160', tipo: 'moto', ano: 2022 },
	{ numero: 29, titulo: 'Renault Duster', tipo: 'carro', ano: 2016 },
	{ numero: 30, titulo: 'VW Gol Track', tipo: 'carro', ano: 2014 },
	{ numero: 117, titulo: 'Honda HR-V EX CVT', tipo: 'carro', ano: 2018 },
	{ numero: 121, titulo: 'Caoa Chery Tiggo 5X', tipo: 'carro', ano: null }
];

const numeros = (consulta: string) => buscar(LOTES, consulta).map((l) => l.numero);

describe('busca lexical na agenda', () => {
	it('vazio mostra tudo', () => expect(numeros('  ')).toEqual([28, 29, 30, 117, 121]));
	it('por palavra, sem acento nem maiúscula', () => expect(numeros('DUSTÉR')).toEqual([29]));
	it('todas as palavras precisam bater', () => expect(numeros('honda moto')).toEqual([28]));
	it('pelo começo da palavra', () => expect(numeros('tig')).toEqual([121]));
	it('pelo número do lote', () => expect(numeros('117')).toEqual([117]));
	it('pelo ano', () => expect(numeros('gol 2014')).toEqual([30]));
	it('separa palavra com hífen', () => expect(numeros('hr v')).toEqual([117]));
	it('não acha pelo meio da palavra', () => expect(numeros('onda')).toEqual([]));
});
