export type Base = { id: number; nome: string; video: string };
export type Gravacao = {
	nome: string;
	video: string;
	eventos: [number, number, number | null, string][];
	lotes: {
		lote: number;
		titulo: string;
		fipe: number | null;
		revenda: string | null;
		lance_maximo: number | null;
		opiniao: string | null;
		taxa: number | null;
	}[];
};

export function codigoVideo(link: string) {
	try {
		const url = new URL(link);
		if (url.hostname === 'youtu.be') return url.pathname.slice(1);
		if (!['youtube.com', 'www.youtube.com', 'm.youtube.com'].includes(url.hostname)) return '';
		return (
			url.searchParams.get('v') ??
			url.pathname.match(/^\/(?:live|embed|shorts)\/([\w-]+)/)?.[1] ??
			''
		);
	} catch {
		return '';
	}
}

export function leituraNoTempo(eventos: Gravacao['eventos'], segundo: number) {
	let inicio = 0,
		fim = eventos.length;
	while (inicio < fim) {
		const meio = Math.floor((inicio + fim) / 2);
		if (eventos[meio][0] <= segundo) inicio = meio + 1;
		else fim = meio;
	}
	return eventos[inicio - 1];
}
