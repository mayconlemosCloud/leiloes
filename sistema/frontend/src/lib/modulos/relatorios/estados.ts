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
			return {
				tom: s.travado ? 'ruim' : 'aviso',
				titulo: s.travado ? 'Fila parada' : 'Na fila',
				detalhe: s.agora || 'Pedido recebido. Chamando a IA…',
				progresso: null
			};
		case 'gerando':
			return {
				tom: s.travado ? 'ruim' : 'marca',
				titulo: s.travado
					? 'IA sem notícia'
					: s.total && s.passo
						? `Gerando ${s.passo}/${s.total}`
						: 'Gerando',
				detalhe: s.agora || 'Preparando a análise',
				progresso: s.total ? s.passo / s.total : null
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

/** Pode pedir (ou pedir de novo)? Também quando a IA parou de dar notícia no meio (o servidor recomeça). */
export function podePedir(s: StatusRelatorio | undefined): boolean {
	return (
		!s ||
		s.estado === 'sem_relatorio' ||
		s.estado === 'falhou' ||
		(s.estado === 'gerando' && !!s.travado)
	);
}

/** "há 2 min", "há 40 s": quanto tempo desde um horário do servidor. */
export function ha(iso: string | null | undefined, agora: number = Date.now()): string {
	if (!iso) return '';
	const s = Math.max(0, Math.round((agora - new Date(iso).getTime()) / 1000));
	return s < 60 ? `há ${s} s` : `há ${Math.floor(s / 60)} min`;
}
