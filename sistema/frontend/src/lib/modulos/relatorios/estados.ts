// O status do relatório em palavras e tom. Um lugar só: etiqueta, botão e ficha leem daqui.

import type { Tom } from '#lib/ui/tom.ts';
import type { Esquema } from '#lib/api/cliente.ts';

export type StatusRelatorio = Esquema<'StatusRelatorio'>;

export interface Descricao {
	tom: Tom;
	titulo: string;
	/** O que a IA está fazendo agora, ou o que a pessoa pode fazer. */
	detalhe: string;
	/** 0 a 1, só enquanto gera. */
	progresso: number | null;
}

export function descrever(s: StatusRelatorio): Descricao {
	switch (s.estado) {
		case 'na_fila':
			return { tom: 'aviso', titulo: 'Na fila', detalhe: 'Começa em instantes', progresso: 0 };
		case 'gerando':
			return {
				tom: 'marca',
				titulo: 'Analisando',
				detalhe: s.agora || 'Preparando a análise',
				progresso: s.total ? s.passo / s.total : 0
			};
		case 'pronto':
			return { tom: 'ok', titulo: 'Análise pronta', detalhe: '', progresso: null };
		case 'falhou':
			return {
				tom: 'ruim',
				titulo: 'Não deu certo',
				detalhe: s.agora || 'Pode tentar de novo.',
				progresso: null
			};
		default:
			return { tom: 'neutro', titulo: 'Sem análise', detalhe: '', progresso: null };
	}
}

/** Pode pedir (ou pedir de novo)? */
export function podePedir(s: StatusRelatorio | undefined): boolean {
	return !s || s.estado === 'sem_relatorio' || s.estado === 'falhou';
}
