import { error } from '@sveltejs/kit';
import type { PageLoad } from './$types';
import type { Gravacao } from '#modulos/ao-vivo';

export const load: PageLoad = async ({ params, fetch }) => {
	const res = await fetch('/api/local/gravacoes/' + params.leilao + '/');
	if (!res.ok) error(404, 'Gravação indisponível');
	return { gravacao: (await res.json()) as Gravacao, id: params.leilao };
};
