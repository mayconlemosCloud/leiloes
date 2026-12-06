import { api, pegar, type Esquema } from '#lib/api/cliente.ts';

export type LeilaoNaLista = Esquema<'LeilaoNaLista'>;
export type Agenda = Esquema<'Agenda'>;
export type LoteNaAgenda = Esquema<'LoteNaAgenda'>;

export function carregarLeiloes(): Promise<LeilaoNaLista[]> {
	return pegar(api.GET('/api/leiloes/'));
}

export function carregarAgenda(leilaoId: number): Promise<Agenda> {
	return pegar(
		api.GET('/api/leiloes/{leilao_id}/agenda', { params: { path: { leilao_id: leilaoId } } })
	);
}

export async function favoritar(loteId: number): Promise<boolean> {
	const r = await pegar(
		api.POST('/api/leiloes/lotes/{lote_id}/favorito', { params: { path: { lote_id: loteId } } })
	);
	return r.favorito;
}
