<script lang="ts">
	// Preço de mercado do lote: mediana dos anúncios (OLX que o painel leu, ou a pesquisa da IA), com o
	// anúncio de referência para conferir. A equipe pode pedir para a IA pesquisar (como no painel atual).
	import { api, pegar, type Esquema } from '#lib/api/cliente.ts';
	import { reais } from '#lib/nucleo/dinheiro.ts';

	let { loteId, equipe = false }: { loteId: number; equipe?: boolean } = $props();

	let dados = $state<Esquema<'MercadoSaida'> | null>(null);
	let erro = $state('');
	const caminho = $derived({ params: { path: { lote_id: loteId } } });

	async function carregar() {
		try {
			dados = await pegar(api.GET('/api/precos/{lote_id}/mercado', caminho));
		} catch {
			dados = null;
		}
	}
	$effect(() => {
		void loteId;
		dados = null;
		void carregar();
	});

	// enquanto a IA pesquisa, pergunta de novo a cada 4 s
	const pesquisando = $derived(dados?.busca?.estado === 'pesquisando');
	$effect(() => {
		if (!pesquisando) return;
		const r = setInterval(() => void carregar(), 4000);
		return () => clearInterval(r);
	});

	async function buscar() {
		erro = '';
		try {
			await pegar(api.POST('/api/precos/{lote_id}/buscar', caminho));
			await carregar();
		} catch {
			erro = 'Não consegui pedir a pesquisa agora.';
		}
	}
</script>

<section class="mercado" aria-label="Preço de mercado">
	<span class="rot">Preço de mercado</span>
	{#if dados?.comum}
		<p class="lin">
			<b class="numero">{reais(Number(dados.comum.mediana))}</b>
			<span class="s">mediana de {dados.comum.anuncios} anúncio(s) · {dados.comum.fonte}</span>
		</p>
		{#if dados.comum.exemplo}
			<p class="s">
				Perto da mediana: {dados.comum.exemplo}
				{#if dados.comum.link}<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- anúncio externo -->
					<a href={dados.comum.link} target="_blank" rel="noopener noreferrer">
						ver anúncio ↗
					</a>{/if}
			</p>
		{/if}
	{/if}
	{#if dados?.leilao}
		<p class="lin">
			<b class="numero">{reais(Number(dados.leilao.mediana))}</b>
			<span class="s">anúncios de carro de leilão ({dados.leilao.anuncios})</span>
			{#if dados.leilao.link}<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- anúncio externo -->
				<a href={dados.leilao.link} target="_blank" rel="noopener noreferrer"> ver ↗ </a>{/if}
		</p>
	{/if}
	{#if dados && !dados.comum && !dados.leilao && !pesquisando}
		<p class="s">Ainda sem preço de anúncios para este lote.</p>
	{/if}
	{#if dados?.busca && dados.busca.estado !== 'pesquisando' && dados.busca.msg}
		<p class="s" class:ruim={dados.busca.estado === 'erro'}>{dados.busca.msg}</p>
	{/if}
	{#if equipe}
		<button type="button" class="lk" disabled={pesquisando} onclick={buscar}>
			{pesquisando
				? (dados?.busca?.msg ?? 'A IA está pesquisando…')
				: dados?.comum
					? 'Pesquisar preço de novo (IA)'
					: 'Pesquisar preço de mercado (IA)'}
		</button>
	{/if}
	{#if erro}<p class="s ruim" role="alert">{erro}</p>{/if}
</section>

<style>
	.mercado {
		display: flex;
		flex-direction: column;
		gap: 4px;
		padding: 12px 14px;
		border-radius: var(--raio-g, 14px);
		background: var(--sup2, transparent);
	}
	.rot {
		font-size: 11px;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--tx2);
	}
	.lin {
		display: flex;
		align-items: baseline;
		flex-wrap: wrap;
		gap: 8px;
	}
	.lin b {
		font-size: 18px;
	}
	.s {
		font-size: 12.5px;
		color: var(--tx2);
	}
	.ruim {
		color: var(--av, #e0a030);
	}
	a,
	.lk {
		font-size: 13px;
		color: var(--marca);
	}
	.lk {
		align-self: flex-start;
		background: none;
		border: 0;
		padding: 0;
		font: inherit;
		font-size: 13px;
		color: var(--marca);
		cursor: pointer;
	}
	.lk:disabled {
		color: var(--tx2);
		cursor: default;
	}
</style>
