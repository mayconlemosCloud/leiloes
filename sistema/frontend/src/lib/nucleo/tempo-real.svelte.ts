// Tempo real com reserva.
//  - Com Centrifugo (servidor): a mensagem chega na hora pelo WebSocket.
//  - Sem ele (PC, rede que bloqueia WebSocket, Centrifugo fora do ar): a tela consulta a API de
//    tempos em tempos. A pessoa vê qual dos dois está valendo (modo).
//  - Ao (re)conectar, busca o estado inteiro na API: o que passou enquanto estava fora não se perde.
// O formato da mensagem é o mesmo da API (o servidor garante), então quem assina trata os dois igual.

import { Centrifuge, type Subscription } from 'centrifuge';

export type Modo = 'ao-vivo' | 'consultando';

let conexao: Centrifuge | null = null;
let tokenAtual = '';
// Registro interno das assinaturas abertas (não aparece na tela, então não precisa ser reativo).
// eslint-disable-next-line svelte/prefer-svelte-reactivity
const ativas = new Set<Assinatura<unknown>>();

function enderecoDoWebSocket(): string {
	const protocolo = location.protocol === 'https:' ? 'wss' : 'ws';
	return `${protocolo}://${location.host}/connection/websocket`;
}

/**
 * Liga (ou troca) a conexão. Quem chama é a conta, toda vez que sabe quem é a pessoa.
 * Token vazio = servidor sem tempo real: todas as assinaturas ficam consultando a API.
 */
export function conectar(token: string, renovar: () => Promise<string>) {
	if (!token) {
		conexao?.disconnect();
		conexao = null;
		tokenAtual = '';
		for (const a of ativas) a.soltar();
		return;
	}
	if (!conexao) {
		conexao = new Centrifuge(enderecoDoWebSocket(), { token, getToken: () => renovar() });
		conexao.connect();
	} else if (token !== tokenAtual) {
		conexao.setToken(token); // entrou ou saiu: reconecta como a pessoa certa
		conexao.disconnect();
		conexao.connect();
	}
	tokenAtual = token;
	for (const a of ativas) a.ligar(conexao);
}

interface Opcoes<T> {
	aoChegar: (dado: T) => void;
	/** Busca o estado inteiro na API (o mesmo formato da mensagem). */
	recarregar: () => Promise<void>;
	/** Milissegundos entre consultas enquanto não há tempo real. */
	intervalo?: number;
}

export class Assinatura<T> {
	modo = $state<Modo>('consultando');
	#sub: Subscription | null = null;
	#relogio: ReturnType<typeof setInterval> | null = null;
	readonly #ao: Opcoes<T>;
	readonly #aoVoltarParaATela = () => {
		if (!document.hidden) this.#buscar();
	};

	constructor(
		readonly canal: string,
		opcoes: Opcoes<T>
	) {
		this.#ao = opcoes;
		ativas.add(this as Assinatura<unknown>);
		document.addEventListener('visibilitychange', this.#aoVoltarParaATela);
		this.#consultar();
		if (conexao) this.ligar(conexao);
	}

	ligar(c: Centrifuge) {
		if (this.#sub) return;
		const anterior = c.getSubscription(this.canal);
		if (anterior) c.removeSubscription(anterior); // outra tela assinou o mesmo canal: esta assume
		const sub = c.newSubscription(this.canal);
		sub.on('publication', (ctx) => this.#ao.aoChegar(ctx.data as T));
		sub.on('subscribed', () => {
			this.modo = 'ao-vivo';
			this.#pararDeConsultar();
			this.#buscar(); // pega o que mudou enquanto estava desconectado
		});
		sub.on('subscribing', () => this.#voltarAConsultar());
		sub.on('unsubscribed', () => this.#voltarAConsultar());
		sub.subscribe();
		this.#sub = sub;
	}

	/** Larga o WebSocket e volta a consultar a API. */
	soltar() {
		if (this.#sub) {
			this.#sub.removeAllListeners();
			if (conexao?.getSubscription(this.canal) === this.#sub) conexao.removeSubscription(this.#sub);
			this.#sub = null;
		}
		this.#voltarAConsultar();
	}

	parar() {
		ativas.delete(this as Assinatura<unknown>);
		document.removeEventListener('visibilitychange', this.#aoVoltarParaATela);
		this.soltar();
		this.#pararDeConsultar();
	}

	#voltarAConsultar() {
		this.modo = 'consultando';
		this.#consultar();
	}

	#consultar() {
		if (this.#relogio) return;
		const intervalo = this.#ao.intervalo ?? 3000;
		this.#relogio = setInterval(() => {
			if (!document.hidden) this.#buscar(); // aba escondida não gasta bateria nem servidor
		}, intervalo);
	}

	#pararDeConsultar() {
		if (this.#relogio) clearInterval(this.#relogio);
		this.#relogio = null;
	}

	#buscar() {
		this.#ao.recarregar().catch(() => {
			/* sem rede agora: a próxima volta tenta de novo */
		});
	}
}
