import { ouErro } from '#lib/api/carregar.ts';
import { carregarRelatorio } from '#modulos/relatorios';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ params }) => ({
	relatorio: await ouErro(carregarRelatorio(params.lote))
});
