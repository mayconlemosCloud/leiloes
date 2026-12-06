import { CHAVE_DO_TEMA, escolhaValida, resolverTema, type EscolhaDeTema } from './tema.ts';

const celular = () => matchMedia('(prefers-color-scheme: dark)');

function ler(): EscolhaDeTema {
	try {
		return escolhaValida(localStorage.getItem(CHAVE_DO_TEMA));
	} catch {
		return 'automatico'; // navegação privada sem localStorage
	}
}

class Aparencia {
	escolha = $state<EscolhaDeTema>(ler());

	constructor() {
		// No automático, se o celular trocar para escuro de noite, a tela acompanha na hora.
		celular().addEventListener('change', () => this.aplicar());
	}

	escolher(escolha: EscolhaDeTema) {
		this.escolha = escolha;
		try {
			localStorage.setItem(CHAVE_DO_TEMA, escolha);
		} catch {
			/* sem localStorage: vale só até fechar */
		}
		this.aplicar();
	}

	aplicar() {
		document.documentElement.dataset.tema = resolverTema(this.escolha, celular().matches);
	}
}

let unica: Aparencia | null = null;

/** A escolha de tema da pessoa (Automático, Claro ou Escuro). Uma só para o app inteiro. */
export function aparencia(): Aparencia {
	unica ??= new Aparencia();
	return unica;
}
