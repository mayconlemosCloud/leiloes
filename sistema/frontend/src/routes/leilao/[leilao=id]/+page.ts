import { ouErro } from '#lib/api/carregar.ts';
import { carregarAgenda } from '#modulos/leiloes';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ params }) => ({
	agenda: await ouErro(carregarAgenda(params.leilao))
});
