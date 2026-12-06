<script lang="ts">
	// Perguntar sobre cada bloco da análise (protótipo design/prototipo-perguntar-analise.html).
	// No computador fica ao lado do relatório; no celular sobe por cima. A conversa não muda a análise:
	// "Corrigir a análise com isso" é o Refazer (só a equipe).
	import { FalhaDaApi } from '#lib/api/cliente.ts';
	import { Conversa, corrigirAnalise, type PerguntaDaConversa } from './relatorios.svelte.ts';

	let {
		loteId,
		bloco,
		equipe,
		aoFechar
	}: {
		loteId: number;
		/** a chave do bloco perguntado (margem, parecer, mercado, pecas...). */
		bloco: string;
		equipe: boolean;
		aoFechar: () => void;
	} = $props();

	const BLOCOS: Record<string, { nome: string; sugestoes: string[] }> = {
		margem: {
			nome: 'Até quanto dar de lance',
			sugestoes: ['Por que esse lance máximo?', 'Quanto eu lucro no lance de agora?']
		},
		parecer: {
			nome: 'Parecer sobre o lote',
			sugestoes: ['Por que esse veredito?', 'O que tirou nota?']
		},
		origem: {
			nome: 'Origem, documento e edital',
			sugestoes: ['O documento tem algum problema?', 'Quem paga os débitos?']
		},
		mercado: {
			nome: 'Mercado de revenda',
			sugestoes: [
				'Por quanto você revende?',
				'Quais anúncios você usou?',
				'Por que vende abaixo da OLX?'
			]
		},
		fortes: { nome: 'Pontos fortes', sugestoes: ['O que mais pesa a favor?'] },
		pecas: {
			nome: 'Peças e conserto',
			sugestoes: ['Quanto fica o conserto todo?', 'Essas peças servem nesse ano?']
		},
		riscos: {
			nome: 'Riscos e problemas conhecidos',
			sugestoes: ['Qual risco é o mais grave?', 'Como confiro isso na visita?']
		},
		fotos: {
			nome: 'O que a IA viu nas fotos',
			sugestoes: ['Alguma foto mostra batida?', 'O que você não conseguiu ver?']
		},
		visita: { nome: 'Na visita ao pátio', sugestoes: ['O que olho primeiro no pátio?'] },
		fontes: { nome: 'Fontes que a IA consultou', sugestoes: ['Essas fontes são confiáveis?'] }
	};

	const conversa = new Conversa();
	$effect(() => {
		void conversa.carregar(loteId);
		return () => conversa.parar();
	});

	let texto = $state('');
	let rolo = $state<HTMLDivElement>();
	const atual = $derived(BLOCOS[bloco] ?? { nome: bloco, sugestoes: [] });
	const nome = (b: string) => BLOCOS[b]?.nome ?? b;

	// rola para a última mensagem quando chega pergunta ou resposta
	$effect(() => {
		void conversa.perguntas;
		void conversa.perguntas.at(-1)?.estado;
		queueMicrotask(() => rolo?.scrollTo({ top: rolo.scrollHeight }));
	});

	async function enviar(t = texto) {
		if (!t.trim() || conversa.esperando) return;
		await conversa.perguntar(bloco, t);
		if (!conversa.erro) texto = '';
	}

	let corrigindo = $state(0),
		corrigido = $state(0),
		erroCorrigir = $state('');
	async function corrigir(p: PerguntaDaConversa) {
		corrigindo = p.id;
		erroCorrigir = '';
		try {
			await corrigirAnalise(loteId, `${p.texto}\nNa conversa você respondeu: ${p.resposta}`);
			corrigido = p.id;
		} catch (e) {
			erroCorrigir = e instanceof FalhaDaApi ? e.message : 'Não consegui pedir a correção.';
		} finally {
			corrigindo = 0;
		}
	}
	const link = (base: string) => base.match(/https?:\/\/\S+/)?.[0];
</script>

<button type="button" class="veu" aria-label="Fechar a conversa" onclick={aoFechar}></button>
<aside class="conversa" aria-label="Perguntar sobre a análise">
	<div class="puxador" aria-hidden="true"></div>
	<header>
		<button type="button" class="fechar" aria-label="Fechar" onclick={aoFechar}>✕</button>
		<b>Perguntar sobre a análise</b>
		<span class="sobre">sobre: <i>{atual.nome}</i></span>
	</header>

	<div class="msgs" bind:this={rolo} role="log" aria-live="polite">
		{#each conversa.perguntas as p, i (p.id)}
			{#if i === 0 || conversa.perguntas[i - 1].bloco !== p.bloco}
				<p class="marcador">— sobre: {nome(p.bloco)} —</p>
			{/if}
			<div class="eu">{p.texto}</div>
			{#if p.estado === 'pronta'}
				<div class="ia">
					{p.resposta}
					{#if p.base}<span class="base">
							base: {p.base}
							{#if link(p.base)}<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- fonte externa -->
								<a href={link(p.base)} target="_blank" rel="noopener noreferrer">abrir ↗</a>{/if}
						</span>{/if}
				</div>
				{#if p.corrigir && equipe}
					{#if corrigido === p.id}
						<p class="feito" role="status">
							Pedido: a análise está sendo refeita com isso. Volte ao lote para acompanhar.
						</p>
					{:else}
						<button
							type="button"
							class="corrigir"
							disabled={corrigindo === p.id}
							onclick={() => corrigir(p)}
						>
							{corrigindo === p.id ? 'Pedindo…' : '↻ Corrigir a análise com isso'}
						</button>
					{/if}
				{:else if p.corrigir}
					<p class="feito">A resposta aponta um erro na análise. Peça à equipe para refazer.</p>
				{/if}
			{:else if p.estado === 'falhou'}
				<p class="falhou" role="alert">{p.agora || 'Não deu para responder.'} Pergunte de novo.</p>
			{:else}
				<div class="pensando" role="status">
					<i aria-hidden="true"></i>
					{p.agora || 'Na fila da IA…'}
				</div>
			{/if}
		{:else}
			<p class="vazio">
				Pergunte o que quiser sobre “{atual.nome}”. Ela pode pesquisar, olhar as fotos de novo e ver
				um vídeo do YouTube (cole o link), e diz de onde tirou cada coisa.
			</p>
		{/each}
	</div>

	{#if erroCorrigir}<p class="falhou" role="alert">{erroCorrigir}</p>{/if}
	{#if conversa.erro}<p class="falhou" role="alert">{conversa.erro}</p>{/if}
	{#if atual.sugestoes.length}
		<div class="sugest">
			{#each atual.sugestoes as s (s)}
				<button type="button" disabled={conversa.esperando} onclick={() => enviar(s)}>{s}</button>
			{/each}
		</div>
	{/if}
	<form
		class="caixa"
		onsubmit={(e) => {
			e.preventDefault();
			void enviar();
		}}
	>
		<input
			aria-label="Sua pergunta"
			placeholder="Pergunte sobre {atual.nome.toLowerCase()}…"
			bind:value={texto}
			maxlength="1000"
		/>
		<button type="submit" disabled={conversa.esperando || !texto.trim()}>Enviar</button>
	</form>
	<p class="rodape">
		{#if conversa.perguntas.at(-1)?.ia}Responde: {conversa.perguntas.at(-1)?.ia}.{/if}
		Tem internet, as fotos do lote e lê vídeo do YouTube (cole o link). Não muda a análise sozinha.
	</p>
</aside>

<style>
	.veu {
		position: fixed;
		inset: 0;
		z-index: 40;
		border: 0;
		background: rgb(10 8 20 / 0.35);
	}
	.conversa {
		position: fixed;
		left: 0;
		right: 0;
		bottom: 0;
		height: 82dvh;
		z-index: 41;
		background: var(--sup);
		border-radius: 22px 22px 0 0;
		box-shadow: 0 -10px 40px rgb(0 0 0 / 0.25);
		display: flex;
		flex-direction: column;
		padding-bottom: env(safe-area-inset-bottom);
	}
	.puxador {
		width: 40px;
		height: 5px;
		border-radius: 9px;
		background: var(--ln2);
		margin: 8px auto 0;
		flex: none;
	}
	@media (min-width: 1024px) {
		/* computador: coluna fixa ao lado do relatório, sem véu */
		.veu {
			display: none;
		}
		.conversa {
			left: auto;
			top: 0;
			height: 100dvh;
			width: 400px;
			border-radius: 0;
			box-shadow: -1px 0 0 var(--ln);
		}
		.puxador {
			display: none;
		}
	}
	header {
		padding: 12px 14px;
		border-bottom: 1px solid var(--ln);
		display: flex;
		flex-direction: column;
		gap: 6px;
		align-items: flex-start;
	}
	header b {
		font-size: 15px;
	}
	.fechar {
		align-self: flex-end;
		margin-bottom: -26px;
		border: 0;
		background: none;
		font-size: 18px;
		color: var(--tx2);
		cursor: pointer;
		padding: 2px 6px;
	}
	.sobre {
		font-size: 12px;
		font-weight: 700;
		background: var(--sup2);
		border-radius: 999px;
		padding: 4px 10px;
		color: var(--tx2);
	}
	.sobre i {
		font-style: normal;
		color: var(--marca-t);
	}
	.msgs {
		flex: 1;
		overflow: auto;
		padding: 12px 14px;
		display: flex;
		flex-direction: column;
		gap: 10px;
	}
	.marcador {
		font-size: 11px;
		font-weight: 700;
		color: var(--tx3);
		text-align: center;
	}
	.eu {
		align-self: flex-end;
		background: var(--marca);
		color: #fff;
		border-radius: 16px 16px 4px 16px;
		padding: 9px 12px;
		font-size: 13.5px;
		max-width: 85%;
		white-space: pre-wrap;
	}
	.ia {
		align-self: flex-start;
		background: var(--sup2);
		border-radius: 16px 16px 16px 4px;
		padding: 10px 12px;
		font-size: 13.5px;
		line-height: 1.5;
		max-width: 92%;
		white-space: pre-wrap;
	}
	.base {
		display: block;
		margin-top: 6px;
		font-size: 11.5px;
		color: var(--tx3);
	}
	.base a {
		color: var(--marca-t);
		font-weight: 700;
	}
	.pensando {
		display: flex;
		gap: 8px;
		align-items: center;
		font-size: 12.5px;
		color: var(--tx2);
	}
	.pensando i {
		flex: none;
		width: 12px;
		height: 12px;
		border: 2px solid var(--marca);
		border-right-color: transparent;
		border-radius: 50%;
		animation: gira 0.8s linear infinite;
	}
	@keyframes gira {
		to {
			transform: rotate(360deg);
		}
	}
	.corrigir {
		align-self: flex-start;
		border: 0;
		background: var(--av-s);
		color: var(--av-t);
		font: inherit;
		font-weight: 800;
		font-size: 12.5px;
		border-radius: 999px;
		padding: 8px 12px;
		cursor: pointer;
	}
	.feito,
	.vazio {
		font-size: 12.5px;
		color: var(--tx2);
	}
	.falhou {
		font-size: 12.5px;
		color: var(--rv-t);
		padding: 0 14px;
	}
	.msgs .falhou {
		padding: 0;
	}
	.sugest {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
		padding: 0 14px 8px;
	}
	.sugest button {
		border: 1px solid var(--ln2);
		background: var(--sup);
		color: var(--tx);
		font: inherit;
		font-size: 12.5px;
		border-radius: 999px;
		padding: 7px 11px;
		cursor: pointer;
	}
	.sugest button:disabled {
		opacity: 0.5;
		cursor: default;
	}
	.caixa {
		display: flex;
		gap: 6px;
		padding: 10px 14px;
		border-top: 1px solid var(--ln);
	}
	.caixa input {
		flex: 1;
		min-width: 0;
		height: 44px;
		border-radius: 12px;
		border: 0;
		box-shadow: 0 0 0 1px var(--ln2);
		background: var(--sup2);
		color: var(--tx);
		padding: 0 12px;
		font: inherit;
		font-size: 16px;
	}
	.caixa input:focus {
		outline: none;
		box-shadow: 0 0 0 2px var(--marca);
	}
	.caixa button {
		border: 0;
		background: var(--marca);
		color: #fff;
		font: inherit;
		font-weight: 800;
		border-radius: 12px;
		padding: 0 14px;
		cursor: pointer;
	}
	.caixa button:disabled {
		opacity: 0.5;
		cursor: default;
	}
	.rodape {
		font-size: 11px;
		color: var(--tx3);
		padding: 0 14px 10px;
	}
</style>
