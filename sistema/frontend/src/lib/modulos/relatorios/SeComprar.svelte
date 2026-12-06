<script lang="ts">
	// "Se comprar nesse lance" + "E se eu der…" (protótipo design/prototipo-calculadora-ao-vivo.html).
	// A conta é do servidor: o simulador pergunta a ele com o lance digitado.
	import { reais } from '#lib/nucleo/dinheiro.ts';
	import { carregarRevenda, type Revenda } from './relatorios.svelte.ts';
	import ReguaDeLance from './ReguaDeLance.svelte';

	let { loteId, revenda }: { loteId: number; revenda: Revenda } = $props();

	const s = $derived(revenda.simulacao);

	let digitado = $state('');
	let simulado = $state.raw<Revenda | null>(null);
	let pedido = 0;
	const valor = $derived(Number(digitado.replace(/\D/g, '')) || 0);
	$effect(() => {
		const lance = valor;
		const n = ++pedido;
		if (!lance) {
			simulado = null;
			return;
		}
		const t = setTimeout(() => {
			carregarRevenda(loteId, lance)
				.then((r) => {
					if (n === pedido) simulado = r;
				})
				.catch(() => {});
		}, 250);
		return () => clearTimeout(t);
	});
	function somar(n: number) {
		const base = valor || s?.lance || 0;
		digitado = (base + n).toLocaleString('pt-BR');
	}
	const boa = $derived(simulado?.simulacao?.vendas.find((v) => v.chave === 'boa'));
</script>

<section class="se-comprar" aria-label="Se comprar nesse lance">
	{#if revenda.comum}
		<p class="olx">
			<span>Usado na OLX (sem leilão)</span>
			<b class="numero">{reais(revenda.comum.mediana)}</b>
			<small>
				preço do meio de {revenda.comum.anuncios} anúncios{#if revenda.vantagem}
					· o seu precisa sair por <b class="numero">{reais(revenda.preco_alvo)}</b>{/if}
			</small>
		</p>
	{/if}
	{#if s}
		<h3 class="rot">Se comprar por {reais(s.lance)}</h3>
		<p class="s">Você pagaria <b class="numero">{reais(s.total)}</b> (lance + comissão + taxa).</p>
		<ul>
			{#each s.vendas as v (v.chave)}
				<li>
					<span>{v.como} · {v.prazo}</span>
					<b class="numero">{reais(v.revenda)}</b>
					<small class:pos={v.sobra >= 0} class:neg={v.sobra < 0}>
						{v.sobra >= 0 ? 'você lucra' : 'você perde'}
						{reais(Math.abs(v.sobra))}
					</small>
				</li>
			{/each}
		</ul>
	{/if}

	<h3 class="rot">E se eu der…</h3>
	<div class="sim">
		<input
			inputmode="numeric"
			aria-label="Lance para simular"
			placeholder={s ? reais(s.lance) : 'R$ 0'}
			bind:value={digitado}
		/>
		<button type="button" onclick={() => somar(1000)}>+1 mil</button>
		<button type="button" onclick={() => somar(5000)}>+5 mil</button>
	</div>
	{#if simulado?.simulacao}
		<p class="s" role="status">
			Pagaria <b class="numero">{reais(simulado.simulacao.total)}</b>.
			{#if boa}Vendendo normal ({reais(boa.revenda)}):
				<b class:pos={boa.sobra >= 0} class:neg={boa.sobra < 0}>
					{boa.sobra >= 0 ? 'você lucra' : 'você perde'}
					{reais(Math.abs(boa.sobra))}
				</b>.{/if}
		</p>
		<ReguaDeLance revenda={simulado} />
	{/if}
</section>

<style>
	.se-comprar {
		display: flex;
		flex-direction: column;
		gap: 6px;
	}
	.olx {
		display: grid;
		grid-template-columns: 1fr auto;
		gap: 0 10px;
		padding: 10px 12px;
		border-radius: 12px;
		background: var(--sup2);
		font-size: 14px;
		margin: 0 0 4px;
	}
	.olx small {
		grid-column: 1 / -1;
		font-size: 12.5px;
		color: var(--tx2);
	}
	.rot {
		font-size: 11px;
		letter-spacing: 0.07em;
		text-transform: uppercase;
		color: var(--tx2);
		font-weight: 700;
		margin-top: 6px;
	}
	.s {
		font-size: 13px;
		color: var(--tx2);
	}
	ul {
		list-style: none;
		padding: 0;
		margin: 0;
	}
	li {
		display: grid;
		grid-template-columns: 1fr auto;
		gap: 2px 10px;
		padding: 9px 0;
		border-top: 1px solid var(--ln);
		font-size: 13px;
	}
	li:first-child {
		border-top: 0;
	}
	li small {
		grid-column: 1 / -1;
		font-size: 11.5px;
		color: var(--tx3);
	}
	.pos {
		color: var(--ok-t);
		font-weight: 800;
	}
	.neg {
		color: var(--rv-t);
		font-weight: 800;
	}
	.sim {
		display: flex;
		gap: 6px;
	}
	input {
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
		font-weight: 800;
		font-size: 16px;
	}
	input:focus {
		outline: none;
		box-shadow: 0 0 0 2px var(--marca);
	}
	button {
		flex: none;
		white-space: nowrap;
		height: 44px;
		border-radius: 12px;
		border: 0;
		background: var(--sup2);
		color: var(--tx);
		font: inherit;
		font-weight: 800;
		padding: 0 10px;
		cursor: pointer;
		box-shadow: 0 0 0 1px var(--ln2);
	}
</style>
