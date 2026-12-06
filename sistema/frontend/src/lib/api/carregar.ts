import { error } from '@sveltejs/kit';
import { FalhaDaApi } from './cliente.ts';

/** Para os `load` das páginas: falha da API vira a página de erro com a mensagem do servidor. */
export async function ouErro<T>(promessa: Promise<T>): Promise<T> {
	try {
		return await promessa;
	} catch (e) {
		if (e instanceof FalhaDaApi) error(e.status || 503, e.message);
		throw e;
	}
}
