// Cadastro à mão do leilão (nada vem do site do leiloeiro) e o leitor do vídeo de cada leilão.
import { api, pegar, type Esquema } from '#lib/api/cliente.ts';

export type LeilaoNovo = Esquema<'LeilaoNovo'>;
export type LoteNovo = Esquema<'LoteNovo'>;
export type Leitor = Esquema<'LeitorSituacao'>;

const numero = (t: string) => {
	const limpo = t.replace(/r\$|\s/gi, '');
	if (!limpo) return null;
	// "47.526,00" ou "47526" ou "47526.5"
	const n = Number(limpo.includes(',') ? limpo.replace(/\./g, '').replace(',', '.') : limpo);
	return Number.isFinite(n) ? n : NaN;
};

/** Uma linha por lote: número; nome; ano; FIPE; lance inicial; taxa; descrição; link do lote (só número e nome são obrigatórios).
 * Aceita ";" ou TAB, então dá para colar direto de uma planilha. Devolve os lotes ou a 1ª linha com erro. */
export function lerLotes(texto: string): { lotes: LoteNovo[]; erro: string } {
	const lotes: LoteNovo[] = [];
	const linhas = texto.split(/\r?\n/);
	for (let i = 0; i < linhas.length; i++) {
		const linha = linhas[i].trim();
		if (!linha) continue;
		const [num, titulo = '', ano = '', fipe = '', inicial = '', taxa = '', ...resto] = linha
			.split(/\t|;/)
			.map((c) => c.trim());
		const n = Number(num);
		if (!Number.isInteger(n) || n <= 0)
			return { lotes, erro: `Linha ${i + 1}: comece pelo número do lote.` };
		if (!titulo) return { lotes, erro: `Linha ${i + 1}: falta o nome do carro.` };
		const valores = [numero(fipe), numero(inicial), numero(taxa)];
		if (valores.some((v) => Number.isNaN(v)))
			return { lotes, erro: `Linha ${i + 1}: algum valor não é número.` };
		const a = ano ? Number(ano) : null;
		lotes.push({
			numero: n,
			titulo,
			tipo: /\b(moto|honda (pcx|cg|biz)|yamaha|shineray)\b/i.test(titulo) ? 'moto' : 'carro',
			ano: a && Number.isInteger(a) ? a : null,
			fipe: valores[0],
			lance_inicial: valores[1],
			taxa: valores[2],
			// a célula que começa com http é o link do lote no site; o resto é a descrição
			link: resto.find((r) => /^https?:\/\//i.test(r)) ?? '',
			descricao: resto.filter((r) => !/^https?:\/\//i.test(r)).join('; ')
		});
	}
	return { lotes, erro: lotes.length ? '' : 'Digite pelo menos um lote.' };
}

/** Volta a lista para o mesmo formato de texto (para corrigir). */
export function lotesEmTexto(lotes: Esquema<'LoteNaAgenda'>[]): string {
	const v = (x: number | string | null | undefined) => (x == null ? '' : String(x));
	return lotes
		.map((l) =>
			[l.numero, l.titulo, v(l.ano), v(l.fipe), v(l.lance_inicial), v(l.taxa), l.descricao, l.link]
				.join('; ')
				.replace(/(; )+$/, '')
		)
		.join('\n');
}

export type Guardado = Esquema<'LeilaoGuardadoSaida'>;

/** Leilões que já estão no banco do painel atual (inclusive os que já passaram, sem link). */
export function noPainel(): Promise<Guardado[]> {
	return pegar(api.GET('/api/leiloes/painel'));
}

export async function trazerDoPainel(painelId: number): Promise<number> {
	const r = await pegar(
		api.POST('/api/leiloes/painel/{painel_id}', { params: { path: { painel_id: painelId } } })
	);
	return r.id;
}

export async function importarDeNovo(id: number) {
	return pegar(
		api.POST('/api/leiloes/{leilao_id}/importar', { params: { path: { leilao_id: id } } })
	);
}

export async function salvarLeilao(dados: LeilaoNovo, id?: number): Promise<number> {
	const r = id
		? await pegar(
				api.PUT('/api/leiloes/{leilao_id}', { params: { path: { leilao_id: id } }, body: dados })
			)
		: await pegar(api.POST('/api/leiloes/', { body: dados }));
	return r.id;
}

export function salvarLotes(id: number, lotes: LoteNovo[]) {
	return pegar(
		api.PUT('/api/leiloes/{leilao_id}/lotes', { params: { path: { leilao_id: id } }, body: lotes })
	);
}

const caminho = (id: number) => ({ params: { path: { leilao_id: id } } });

export const leitor = {
	situacao: (id: number) => pegar(api.GET('/api/ao-vivo/{leilao_id}/leitor', caminho(id))),
	ligar: (id: number, desde = '0', video = '', quando: number | null = null) =>
		pegar(
			api.POST('/api/ao-vivo/{leilao_id}/leitor', {
				...caminho(id),
				body: { desde, video, quando }
			})
		),
	desligar: (id: number) => pegar(api.DELETE('/api/ao-vivo/{leilao_id}/leitor', caminho(id)))
};

function cookie(nome: string) {
	const c = document.cookie.split('; ').find((x) => x.startsWith(`${nome}=`));
	return c ? decodeURIComponent(c.slice(nome.length + 1)) : '';
}

/** Fotos do lote enviadas pela equipe (do celular ou do PC). Devolve a agenda atualizada. */
export const fotos = {
	async enviar(loteId: number, arquivos: FileList | File[]) {
		const corpo = new FormData();
		for (const a of arquivos) corpo.append('fotos', a);
		const r = await fetch(`/api/leiloes/lotes/${loteId}/fotos`, {
			method: 'POST',
			body: corpo,
			headers: { 'X-CSRFToken': cookie('csrftoken') }
		});
		if (!r.ok) {
			const e = (await r.json().catch(() => ({}))) as { mensagem?: string };
			throw new Error(e.mensagem ?? 'Não consegui enviar as fotos.');
		}
		return (await r.json()) as Esquema<'Agenda'>;
	},
	apagar: (fotoId: number) =>
		fetch(`/api/leiloes/fotos/${fotoId}`, {
			method: 'DELETE',
			headers: { 'X-CSRFToken': cookie('csrftoken') }
		})
};

/** Análise grátis (sem IA): FIPE oficial + regras. Roda na fila do servidor. */
export async function pedirAnalise(loteId: number) {
	const r = await fetch(`/api/leiloes/lotes/${loteId}/analise`, {
		method: 'POST',
		headers: { 'X-CSRFToken': cookie('csrftoken') }
	});
	if (!r.ok) throw new Error('Não consegui pedir a análise agora.');
}
