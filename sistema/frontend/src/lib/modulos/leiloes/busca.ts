// Busca lexical na agenda: por palavra, sem ligar para acento nem maiúscula.
// Cada palavra digitada precisa começar alguma palavra do lote (número, título, tipo ou ano):
// "gol 2014" acha "VW Gol Track" de 2014; "28" acha o lote 28; "tig" acha "Tiggo".
// A agenda de um leilão cabe na memória (até ~300 lotes), então a busca roda na hora, sem servidor.

export interface Buscavel {
	numero: number;
	titulo: string;
	tipo?: string;
	ano?: number | null;
	descricao?: string;
}

export function normalizar(texto: string): string {
	return texto
		.normalize('NFD')
		.replace(/\p{M}/gu, '') // tira acento
		.toLowerCase();
}

function palavras(texto: string): string[] {
	return normalizar(texto)
		.split(/[^a-z0-9]+/)
		.filter(Boolean);
}

export function buscar<T extends Buscavel>(itens: T[], consulta: string): T[] {
	const termos = palavras(consulta);
	if (termos.length === 0) return itens;
	return itens.filter((item) => {
		const doItem = palavras(
			`${item.numero} ${item.titulo} ${item.tipo ?? ''} ${item.ano ?? ''} ${item.descricao ?? ''}`
		);
		return termos.every((termo) => doItem.some((p) => p.startsWith(termo)));
	});
}

/** Onde a palavra apareceu na descrição: um pedaço do texto em volta, com a parte achada separada
 * para a tela destacar. Null se não está na descrição (aí o nome do lote já mostra). */
export function trecho(
	texto: string | undefined,
	consulta: string,
	raio = 38
): { antes: string; achado: string; depois: string } | null {
	if (!texto) return null;
	const alvo = normalizar(texto); // mesmo tamanho do texto: NFD + tirar acento volta ao original
	for (const termo of palavras(consulta)) {
		const m = new RegExp(`(^|[^a-z0-9])(${termo}[a-z0-9]*)`).exec(alvo);
		if (!m) continue;
		const i = m.index + m[1].length,
			fim = i + m[2].length;
		const ini = Math.max(0, i - raio),
			ate = Math.min(texto.length, fim + raio);
		return {
			antes: (ini > 0 ? '…' : '') + texto.slice(ini, i),
			achado: texto.slice(i, fim),
			depois: texto.slice(fim, ate) + (ate < texto.length ? '…' : '')
		};
	}
	return null;
}
