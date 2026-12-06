<script lang="ts">
	// "Se comprar nesse lance" + "E se eu der…" (protótipo design/prototipo-calculadora-ao-vivo.html).
	// A conta é do servidor: o simulador pergunta a ele com o lance digitado.
	import { porcento, reais } from '#lib/nucleo/dinheiro.ts';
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
	// do mais lento (mais caro) ao mais rápido, como na tabela que o usuário pediu
	const lenta = $derived(s ? [...s.vendas].reverse() : []);
	const lucra = $derived(lenta.filter((v) => v.sobra > 0));
	const CURTO: Record<string, string> = {
		otima: 'sem pressa',
		boa: 'normal',
		apertada: 'logo',
		no_limite: 'para lojista'
	};
	const boa = $derived(simulado?.simulacao?.vendas.find((v) => v.chave === 'boa'));
</script>

<section class="se-comprar" aria-label="Se comprar nesse lance">
	<!-- do jeito que o usuário entendeu (06/12): OLX → quanto pagaria → tabela vende por / pagou / lucro -->
	{#if revenda.comum}
		<h3 class="rot">Quanto sai na OLX (carro sem leilão)</h3>
		<p class="olx">
			{#if revenda.comum.minimo != null && revenda.comum.maximo != null}
				De <b class="numero">{reais(revenda.comum.minimo)}</b> a
				<b class="numero">{reais(revenda.comum.maximo)}</b> ·
			{/if}
			preço do meio <b class="numero">{reais(revenda.comum.mediana)}</b>
			<small>({revenda.comum.anuncios} anúncios)</small>
		</p>
	{/if}
	{#if s}
		<h3 class="rot">Quanto você pagaria</h3>
		<p class="conta numero">
			{reais(s.lance)} de lance + {reais(s.comissao)} de comissão + {reais(s.taxa)} de taxa =
			<b>{reais(s.total)}</b>
		</p>

		<h3 class="rot">Quanto você lucraria</h3>
		<table>
			<thead>
				<tr><th>Como você vende</th><th>Vende por</th><th>Pagou</th><th>Lucro</th></tr>
			</thead>
			<tbody>
				{#each lenta as v (v.chave)}
					<tr>
						<td>{v.como} <small>{v.prazo}</small></td>
						<td class="numero">{reais(v.revenda)}</td>
						<td class="numero">{reais(s.total)}</td>
						<td class="numero" class:pos={v.sobra >= 0} class:neg={v.sobra < 0}>
							{v.sobra >= 0 ? '+' : '−'}
							{reais(Math.abs(v.sobra))}
						</td>
					</tr>
				{/each}
			</tbody>
		</table>

		{#if revenda.comum && revenda.vantagem_pct != null}
			<p class="s">
				<b>Por que vende por menos que a OLX:</b> carro de leilão vende mais barato. O sistema tira
				{porcento(revenda.vantagem_pct)} do preço da OLX: {reais(revenda.comum.mediana)} vira cerca de
				<b class="numero">{reais(revenda.preco_alvo)}</b>. Vendendo rápido, ainda entra mais
				desconto de negociação.
			</p>
		{/if}
		<p class="resumo">
			<b>Resumo:</b>
			{#if !lucra.length}
				a {reais(s.lance)} você tem prejuízo em qualquer forma de vender.
			{:else if lucra.length === lenta.length}
				a {reais(s.lance)} você lucra em qualquer forma de vender.
			{:else}
				a {reais(s.lance)} você só lucra vendendo {lucra.map((v) => CURTO[v.chave]).join(' ou ')}.
			{/if}
			{#if s.lance > revenda.cortes.bom}
				Para lucrar {porcento(revenda.lucro_minimo_pct)} mesmo vendendo logo, o lance teria que ficar
				<b class="numero">até {reais(revenda.cortes.bom)}</b>.
			{/if}
		</p>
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
	.olx,
	.conta {
		font-size: 14px;
		margin: 0;
	}
	.olx small {
		color: var(--tx2);
	}
	.conta b {
		font-weight: 800;
	}
	table {
		width: 100%;
		border-collapse: collapse;
		font-size: 13px;
	}
	th {
		text-align: right;
		font-size: 11px;
		color: var(--tx2);
		font-weight: 700;
		padding: 0 0 4px 6px;
	}
	th:first-child,
	td:first-child {
		text-align: left;
		padding-left: 0;
	}
	td {
		text-align: right;
		padding: 8px 0 8px 6px;
		border-top: 1px solid var(--ln);
		white-space: nowrap;
	}
	td:first-child {
		white-space: normal;
	}
	td small {
		display: block;
		color: var(--tx3);
		font-size: 11.5px;
	}
	td.pos {
		color: var(--ok-t);
		font-weight: 800;
	}
	td.neg {
		color: var(--rv-t);
		font-weight: 800;
	}
	.resumo {
		font-size: 13.5px;
		line-height: 1.45;
		background: var(--sup2);
		border-radius: 12px;
		padding: 10px 12px;
		margin: 4px 0 0;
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
