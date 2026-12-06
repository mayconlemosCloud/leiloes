import { api, FalhaDaApi, pegar, type Esquema } from '#lib/api/cliente.ts';
import { Assinatura, type Modo } from '#lib/nucleo/tempo-real.svelte.ts';
import { maisNovo } from '#lib/nucleo/versao.ts';

export type Placar = Esquema<'PlacarSaida'>;

/** O placar de um leilão, sempre na versão mais nova que chegou (API ou tempo real). */
export class PlacarAoVivo {
	atual = $state<Placar | null>(null);
	erro = $state('');
	#assinatura = $state.raw<Assinatura<Placar> | null>(null);
	#parado = false;
	#novaTentativa: ReturnType<typeof setTimeout> | null = null;

	constructor(readonly leilaoId: number) {}

	get modo(): Modo {
		return this.#assinatura?.modo ?? 'consultando';
	}

	async iniciar() {
		try {
			await this.recarregar();
		} catch (e) {
			this.erro = e instanceof FalhaDaApi ? e.message : 'Não deu para carregar o placar.';
			if (!this.#parado) this.#novaTentativa = setTimeout(() => void this.iniciar(), 3000);
			return;
		}
		if (this.#parado || !this.atual) return;
		this.#assinatura = new Assinatura<Placar>(this.atual.canal, {
			aoChegar: (p) => this.receber(p),
			recarregar: () => this.recarregar(),
			intervalo: 2000
		});
	}

	async recarregar() {
		this.receber(
			await pegar(
				api.GET('/api/ao-vivo/{leilao_id}/placar', {
					params: { path: { leilao_id: this.leilaoId } }
				})
			)
		);
		this.erro = '';
	}

	receber(p: Placar) {
		if (maisNovo(this.atual, p)) this.atual = p;
	}

	parar() {
		this.#parado = true;
		if (this.#novaTentativa) clearTimeout(this.#novaTentativa);
		this.#assinatura?.parar();
	}
}
