// Cliente da API com tipos gerados do contrato (npm run contrato). Se o servidor mudar um campo,
// o TypeScript acusa aqui na tela antes de ir para produção.

import createClient, { type Middleware } from 'openapi-fetch';
import type { components, paths } from './gerado/schema';

export type Esquema<Nome extends keyof components['schemas']> = components['schemas'][Nome];

function lerCookie(nome: string): string {
	const achado = document.cookie.split('; ').find((c) => c.startsWith(`${nome}=`));
	return achado ? decodeURIComponent(achado.slice(nome.length + 1)) : '';
}

// O Django só aceita POST com o cookie de proteção ecoado no cabeçalho (contra CSRF).
const protecao: Middleware = {
	onRequest({ request }) {
		if (request.method !== 'GET') request.headers.set('X-CSRFToken', lerCookie('csrftoken'));
		return request;
	}
};

export const api = createClient<paths>({ baseUrl: globalThis.location?.origin ?? '' });
api.use(protecao);

/** Erro de regra no formato único do servidor: código para a tela decidir, mensagem para a pessoa. */
export class FalhaDaApi extends Error {
	constructor(
		readonly status: number,
		readonly codigo: string,
		mensagem: string
	) {
		super(mensagem);
	}
}

const MENSAGENS: Record<number, string> = {
	0: 'Sem conexão com o servidor. Confira a internet.',
	401: 'Entre na sua conta para continuar.',
	403: 'A página ficou velha. Recarregue e tente de novo.',
	404: 'Não encontrado.',
	429: 'Muitas tentativas. Espere um minuto.'
};

interface Resposta<T> {
	data?: T;
	error?: unknown;
	response: Response;
}

/** Devolve os dados ou lança FalhaDaApi com uma mensagem que a pessoa entende. */
export async function pegar<T>(chamada: Promise<Resposta<T>>): Promise<T> {
	let r: Resposta<T>;
	try {
		r = await chamada;
	} catch {
		throw new FalhaDaApi(0, 'sem_rede', MENSAGENS[0]);
	}
	if (r.response.ok && r.data !== undefined) return r.data;
	const corpo = (r.error ?? {}) as { codigo?: string; mensagem?: string };
	const status = r.response.status;
	throw new FalhaDaApi(
		status,
		corpo.codigo ?? `http_${status}`,
		corpo.mensagem ?? MENSAGENS[status] ?? 'Algo deu errado. Tente de novo.'
	);
}
