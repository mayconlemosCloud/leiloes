import { ouErro } from '#lib/api/carregar.ts';
import { carregarLeiloes } from '#modulos/leiloes';
import type { PageLoad } from './$types';

export const load: PageLoad = async () => ({ leiloes: await ouErro(carregarLeiloes()) });
