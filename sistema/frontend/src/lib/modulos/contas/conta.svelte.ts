import { api, pegar, type Esquema } from '#lib/api/cliente.ts';
import { conectar } from '#lib/nucleo/tempo-real.svelte.ts';

export type Eu = Esquema<'Eu'>;

const VISITANTE: Eu = {
	logado: false,
	nome: '',
	saldo: 0,
	canal_pessoal: '',
	token_tempo_real: '',
	equipe: false
};

async function tokenNovo(): Promise<string> {
	return (await pegar(api.GET('/api/contas/eu'))).token_tempo_real;
}

class Conta {
	eu = $state<Eu>(VISITANTE);
	carregada = $state(false);

	/** Quem é a pessoa, quantos créditos tem e o token do tempo real. Também pega o cookie dos POSTs. */
	async carregar() {
		this.#usar(await pegar(api.GET('/api/contas/eu')));
	}

	async entrar(usuario: string, senha: string) {
		this.#usar(await pegar(api.POST('/api/contas/entrar', { body: { usuario, senha } })));
	}

	async sair() {
		this.#usar(await pegar(api.POST('/api/contas/sair')));
	}

	#usar(eu: Eu) {
		this.eu = eu;
		this.carregada = true;
		conectar(eu.token_tempo_real, tokenNovo);
	}
}

/** A pessoa usando o app. Uma só. */
export const conta = new Conta();
