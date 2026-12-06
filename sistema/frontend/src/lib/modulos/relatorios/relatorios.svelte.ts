import { api, FalhaDaApi, pegar, type Esquema } from '#lib/api/cliente.ts';
import { Assinatura, type Modo } from '#lib/nucleo/tempo-real.svelte.ts';
import { maisNovo } from '#lib/nucleo/versao.ts';
import type { StatusRelatorio } from './estados.ts';

export type RelatorioCompleto = Esquema<'RelatorioCompleto'>;
type Aviso = Omit<StatusRelatorio, 'meu'> & { tipo?: string };

const POR_VEZ = 300; // o servidor aceita até 300 lotes por consulta
const EM_ANDAMENTO = new Set(['na_fila', 'gerando']);

/** O status dos relatórios da pessoa para os lotes que estão na tela. */
export class RelatoriosDosLotes {
	porLote = $state<Record<number, StatusRelatorio>>({});
	pedindo = $state<number | null>(null);
	erro = $state('');
	#assinatura = $state.raw<Assinatura<Aviso> | null>(null);

	/** Ao vivo pelo WebSocket, ou consultando a API de tempos em tempos. */
	get modo(): Modo {
		return this.#assinatura?.modo ?? 'consultando';
	}

	async carregar(ids: number[]) {
		for (let i = 0; i < ids.length; i += POR_VEZ) {
			const lotes = ids.slice(i, i + POR_VEZ);
			const lista = await pegar(
				api.GET('/api/relatorios/status', { params: { query: { lotes } } })
			);
			for (const s of lista) this.receber(s);
		}
	}

	receber(s: StatusRelatorio) {
		const atual = this.porLote[s.lote_id];
		// mesma versão com outro texto: é o servidor avisando que a espera travou (fila parada, IA calada)
		const mesmaComAviso =
			atual?.versao === s.versao && (atual.agora !== s.agora || atual.travado !== s.travado);
		if (maisNovo(atual, s) || mesmaComAviso) this.porLote[s.lote_id] = s;
	}

	/**
	 * Carrega o status dos lotes e assina o canal pessoal: cada passo da IA chega aqui.
	 * Quem entra ou sai troca o canal, então começa do zero (o que era de outra pessoa some da tela).
	 * Devolve como parar.
	 */
	acompanhar(ids: number[], canalPessoal: string): () => void {
		this.porLote = {};
		this.carregar(ids).catch(() => {});
		if (!canalPessoal) return () => {}; // visitante não tem relatório
		const assinatura = new Assinatura<Aviso>(canalPessoal, {
			aoChegar: (aviso) => {
				if (aviso.tipo === 'relatorio') this.receber({ ...aviso, meu: true });
			},
			// sem tempo real, consulta só o que ainda está andando (o resto não muda sozinho)
			recarregar: () => this.carregar(ids.filter((id) => this.#andando(id))),
			intervalo: 1500
		});
		this.#assinatura = assinatura;
		return () => {
			assinatura.parar();
			this.#assinatura = null;
		};
	}

	async pedir(loteId: number) {
		this.erro = '';
		this.pedindo = loteId;
		try {
			const status = await pegar(
				api.POST('/api/relatorios/{lote_id}/pedir', { params: { path: { lote_id: loteId } } })
			);
			this.receber(status);
		} catch (e) {
			this.erro = e instanceof FalhaDaApi ? e.message : 'Algo deu errado. Tente de novo.';
		} finally {
			this.pedindo = null;
		}
	}

	/** Só a equipe: refaz a análise completa. A pergunta (opcional) pede para conferir algo de novo. */
	async refazer(loteId: number, pergunta = '') {
		this.erro = '';
		this.pedindo = loteId;
		try {
			const status = await pegar(
				api.POST('/api/relatorios/{lote_id}/refazer', {
					params: { path: { lote_id: loteId } },
					body: { pergunta }
				})
			);
			this.receber(status);
		} catch (e) {
			this.erro = e instanceof FalhaDaApi ? e.message : 'Algo deu errado. Tente de novo.';
		} finally {
			this.pedindo = null;
		}
	}

	#andando(id: number): boolean {
		const s = this.porLote[id];
		return s !== undefined && EM_ANDAMENTO.has(s.estado);
	}
}

export function carregarRelatorio(loteId: number): Promise<RelatorioCompleto> {
	return pegar(api.GET('/api/relatorios/{lote_id}', { params: { path: { lote_id: loteId } } }));
}

export type Revenda = Esquema<'Revenda'>;

/** Calculadora ao vivo (sem IA): faixas de lance, comparativo da OLX e o que sobra no lance dado. */
export async function carregarRevenda(
	loteId: number,
	lance?: number | null
): Promise<Revenda | null> {
	const r = await pegar(
		api.GET('/api/relatorios/revenda/{lote_id}', {
			params: { path: { lote_id: loteId }, query: lance != null ? { lance } : {} }
		})
	);
	return r.revenda ?? null;
}

/** Acompanha um lote: busca de novo quando o lance muda (espera um instante para juntar lances seguidos). */
export class RevendaAoVivo {
	dados = $state.raw<Revenda | null>(null);
	/** já respondeu para este lote (dados null = o lote não tem preço de mercado). */
	carregado = $state(false);
	#pedido = 0;
	#timer: ReturnType<typeof setTimeout> | undefined;
	#chave = '';

	seguir(loteId: number | null | undefined, lance: number | null | undefined) {
		const chave = `${loteId ?? ''}:${lance ?? ''}`;
		if (chave === this.#chave) return;
		const trocouLote = !this.#chave.startsWith(`${loteId ?? ''}:`);
		this.#chave = chave;
		clearTimeout(this.#timer);
		if (trocouLote) {
			this.dados = null;
			this.carregado = false;
		}
		if (!loteId) return;
		const n = ++this.#pedido;
		this.#timer = setTimeout(
			() => {
				carregarRevenda(loteId, lance)
					.then((r) => {
						if (n !== this.#pedido) return;
						this.dados = r;
						this.carregado = true;
					})
					.catch(() => {});
			},
			trocouLote ? 0 : 250
		);
	}
}

// ── conversa sobre a análise (protótipo design/prototipo-perguntar-analise.html) ──
export type PerguntaDaConversa = Esquema<'PerguntaDaConversa'>;
const ESPERANDO = new Set(['na_fila', 'respondendo']);

/** A conversa da pessoa sobre a análise de um lote. Enquanto a IA responde, consulta a cada 2 s. */
export class Conversa {
	perguntas = $state.raw<PerguntaDaConversa[]>([]);
	erro = $state('');
	enviando = $state(false);
	#lote = 0;
	#relogio: ReturnType<typeof setTimeout> | undefined;

	get esperando(): boolean {
		return this.enviando || this.perguntas.some((p) => ESPERANDO.has(p.estado));
	}

	async carregar(loteId: number) {
		this.#lote = loteId;
		clearTimeout(this.#relogio);
		try {
			this.perguntas = await pegar(
				api.GET('/api/relatorios/{lote_id}/conversa', { params: { path: { lote_id: loteId } } })
			);
		} catch (e) {
			this.erro = e instanceof FalhaDaApi ? e.message : 'Não consegui abrir a conversa.';
			return;
		}
		if (this.perguntas.some((p) => ESPERANDO.has(p.estado)))
			this.#relogio = setTimeout(() => void this.carregar(loteId), 2000);
	}

	async perguntar(bloco: string, texto: string) {
		if (this.esperando || !texto.trim()) return;
		this.erro = '';
		this.enviando = true;
		try {
			const nova = await pegar(
				api.POST('/api/relatorios/{lote_id}/conversa', {
					params: { path: { lote_id: this.#lote } },
					body: { bloco, texto }
				})
			);
			this.perguntas = [...this.perguntas, nova];
			this.#relogio = setTimeout(() => void this.carregar(this.#lote), 1500);
		} catch (e) {
			this.erro = e instanceof FalhaDaApi ? e.message : 'Não consegui mandar a pergunta.';
		} finally {
			this.enviando = false;
		}
	}

	parar() {
		clearTimeout(this.#relogio);
	}
}

/** Só a equipe: "Corrigir a análise com isso" (o Refazer, levando a pergunta e a resposta). */
export async function corrigirAnalise(loteId: number, pergunta: string): Promise<void> {
	await pegar(
		api.POST('/api/relatorios/{lote_id}/refazer', {
			params: { path: { lote_id: loteId } },
			body: { pergunta: pergunta.slice(0, 1000) }
		})
	);
}
