import { ouErro } from '#lib/api/carregar.ts';
import { carregarAgenda } from '#modulos/leiloes';
import type { PageLoad } from './$types';

// /cadastro = leilão novo · /cadastro/3 = corrigir o leilão 3 e ligar o leitor dele.
export const load: PageLoad = async ({ params }) => ({
	agenda: params.leilao ? await ouErro(carregarAgenda(params.leilao)) : null
});
