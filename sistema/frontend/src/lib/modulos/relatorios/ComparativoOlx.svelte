<script lang="ts">
	// Contra quem você disputa na OLX e a vantagem que o carro de leilão precisa dar
	// (protótipo design/prototipo-calculadora-ao-vivo.html). Tudo pronto do servidor.
	import { resolve } from '$app/paths';
	import { reais, porcento } from '#lib/nucleo/dinheiro.ts';
	import type { Revenda } from './relatorios.svelte.ts';

	let { revenda, equipe = false }: { revenda: Revenda; equipe?: boolean } = $props();
	const c = $derived(revenda.cortes);
	const seguro = (u: string | null | undefined) => (u && /^https?:\/\//.test(u) ? u : null);
</script>

<section class="comparativo" aria-label="Contra quem você disputa na OLX">
	<h3 class="rot">Contra quem você disputa na OLX</h3>
	<dl>
		<dt>
			Carro comum (sem leilão)
			<small>
				{revenda.comum
					? `${revenda.comum.anuncios} anúncios · preço do meio`
					: 'nenhum anúncio achado'}
			</small>
		</dt>
		<dd class="numero">{revenda.comum ? reais(revenda.comum.mediana) : '—'}</dd>
		<dt>
			Carro de leilão parecido
			<small>
				{revenda.leilao
					? `${revenda.leilao.anuncios} anúncios · preço do meio`
					: 'nenhum anúncio achado'}
			</small>
		</dt>
		<dd class="numero">{revenda.leilao ? reais(revenda.leilao.mediana) : '—'}</dd>
	</dl>

	<div class="vant">
		<p class="rot">O seu precisa sair por cerca de</p>
		<p class="grande numero">{reais(revenda.preco_alvo)}</p>
		{#if revenda.vantagem != null && revenda.vantagem_pct != null}
			<p class="s">
				<b>{reais(revenda.vantagem)} mais barato ({porcento(revenda.vantagem_pct)})</b> que o comum: é
				a vantagem para alguém escolher um carro de leilão.
			</p>
		{/if}
		<p class="s">{revenda.explicacao}</p>
	</div>
	<p class="links">
		{#if seguro(revenda.comum?.link)}
			<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- busca na OLX -->
			<a href={seguro(revenda.comum?.link)} target="_blank" rel="noopener noreferrer">
				Ver os anúncios na OLX ↗
			</a>
		{/if}
		{#if equipe}<a href={resolve('/configuracoes')}>Premissas ›</a>{/if}
	</p>

	<h3 class="rot">Faixas de lance</h3>
	<ul>
		<li>
			<span><i class="z-otimo"></i>Ótimo</span><b class="numero">até {reais(c.otimo)}</b><small>
				lucro até no repasse
			</small>
		</li>
		<li>
			<span><i class="z-bom"></i>Bom</span><b class="numero">até {reais(c.bom)}</b><small>
				lucro vendendo logo
			</small>
		</li>
		<li>
			<span><i class="z-apertado"></i>Apertado</span><b class="numero">
				até {reais(c.apertado)}
			</b><small>só com calma</small>
		</li>
		<li>
			<span><i class="z-ultrapassou"></i>Ultrapassou</span><b class="numero">
				acima de {reais(c.apertado)}
			</b><small>não sobra o lucro mínimo</small>
		</li>
	</ul>
	<p class="s">
		Lucro mínimo considerado: <b>{porcento(revenda.lucro_minimo_pct)} da revenda</b>. Conserto fica
		fora da conta.
	</p>
</section>

<style>
	.comparativo {
		display: flex;
		flex-direction: column;
		gap: 8px;
	}
	.rot {
		font-size: 11px;
		letter-spacing: 0.07em;
		text-transform: uppercase;
		color: var(--tx2);
		font-weight: 700;
	}
	h3.rot {
		margin-top: 6px;
	}
	dl {
		display: grid;
		grid-template-columns: 1fr auto;
		gap: 6px 10px;
		font-size: 13px;
		margin: 0;
	}
	dd {
		margin: 0;
		font-weight: 800;
		text-align: right;
	}
	small {
		display: block;
		font-size: 11.5px;
		color: var(--tx2);
	}
	.vant {
		background: var(--marca-s);
		border-radius: 14px;
		padding: 12px;
		display: flex;
		flex-direction: column;
		gap: 4px;
	}
	.grande {
		font-size: 22px;
		font-weight: 800;
	}
	.s {
		font-size: 12.5px;
		color: var(--tx2);
		line-height: 1.45;
	}
	.links {
		display: flex;
		gap: 14px;
		flex-wrap: wrap;
	}
	.links a {
		color: var(--marca);
		font-weight: 700;
		font-size: 13px;
	}
	ul {
		list-style: none;
		margin: 0;
		padding: 0;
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
	li span {
		display: flex;
		align-items: center;
		gap: 8px;
		font-weight: 800;
	}
	li small {
		grid-column: 1 / -1;
		color: var(--tx3);
	}
	i {
		width: 10px;
		height: 10px;
		border-radius: 50%;
		display: inline-block;
	}
	.z-otimo {
		background: var(--ok);
	}
	.z-bom {
		background: #7bd3a5;
	}
	.z-apertado {
		background: var(--av);
	}
	.z-ultrapassou {
		background: var(--rv);
	}
</style>
