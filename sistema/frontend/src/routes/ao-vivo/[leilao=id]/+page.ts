import { redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import type { PageLoad } from './$types';

// Ao vivo e Leilão viraram uma tela só (protótipo v6): o link antigo leva para ela.
export const load: PageLoad = ({ params }) => {
	redirect(307, resolve('/leilao/[leilao=id]', { leilao: params.leilao }));
};
