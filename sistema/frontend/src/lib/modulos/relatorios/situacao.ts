// Onde o lance atual cai na margem de revenda. Os cortes vêm prontos do servidor (conta de dinheiro
// mora lá); aqui é só comparar. Os mesmos casos de teste rodam no servidor e na tela
// (sistema/contrato/casos/situacao.json): se um lado mudar a regra, um teste quebra.

import type { Tom } from '#lib/ui/tom.ts';

export type Situacao = 'sobra_rapido' | 'so_sem_pressa' | 'nao_sobra';

export interface Cortes {
	rapido: number; // maior lance que ainda sobra vendendo rápido
	sem_pressa: number; // maior lance que ainda sobra vendendo com tempo
}

export function situacao(lance: number, cortes: Cortes): Situacao {
	if (lance <= cortes.rapido) return 'sobra_rapido';
	if (lance <= cortes.sem_pressa) return 'so_sem_pressa';
	return 'nao_sobra';
}

export const SITUACOES: Record<Situacao, { tom: Tom; texto: string }> = {
	sobra_rapido: { tom: 'ok', texto: 'Sobra vendendo rápido' },
	so_sem_pressa: { tom: 'aviso', texto: 'Só sobra sem pressa' },
	nao_sobra: { tom: 'ruim', texto: 'Não sobra' }
};
