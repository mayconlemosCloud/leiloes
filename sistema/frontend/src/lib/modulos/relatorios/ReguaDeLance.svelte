<script lang="ts">
	// Onde o lance cai: ótimo, bom, apertado ou ultrapassou (protótipo design/prototipo-calculadora-ao-vivo.html).
	// Os cortes e a zona vêm prontos do servidor; aqui só se desenha.
	import { reais } from '#lib/nucleo/dinheiro.ts';
	import type { Revenda } from './relatorios.svelte.ts';

	let { revenda, escuro = false }: { revenda: Revenda; escuro?: boolean } = $props();

	const NOMES = {
		otimo: 'Ótimo',
		bom: 'Bom',
		apertado: 'Apertado',
		ultrapassou: 'Ultrapassou'
	} as const;

	const c = $derived(revenda.cortes);
	const s = $derived(revenda.simulacao);
	const ini = $derived(Math.round(c.otimo * 0.7));
	const fim = $derived(Math.max(Math.round(c.apertado * 1.15), (s?.lance ?? 0) * 1.03));
	const larguras = $derived([
		c.otimo - ini,
		Math.max(0, c.bom - c.otimo),
		Math.max(0, c.apertado - c.bom),
		Math.max(1, fim - c.apertado)
	]);
	const pos = $derived(
		s ? `${Math.min(100, Math.max(0, ((s.lance - ini) / (fim - ini)) * 100))}%` : null
	);
</script>

<div class="regua-lance" class:escuro>
	{#if s}
		<p class="zona">
			<span class="eti z-{s.zona}">● {NOMES[s.zona]}</span>
			<span class="txt">{s.zona_texto}</span>
		</p>
	{/if}
	<div
		class="barra"
		role="img"
		aria-label={s
			? `Lance ${reais(s.lance)}: ${NOMES[s.zona]}`
			: `Ótimo até ${reais(c.otimo)}, bom até ${reais(c.bom)}, apertado até ${reais(c.apertado)}`}
	>
		<i class="z-otimo" style:flex={larguras[0]}></i>
		<i class="z-bom" style:flex={larguras[1]}></i>
		<i class="z-apertado" style:flex={larguras[2]}></i>
		<i class="z-ultrapassou" style:flex={larguras[3]}></i>
		{#if pos}<span class="marca" style:left={pos}></span>{/if}
	</div>
	<div class="cortes" aria-hidden="true">
		<span><b class="numero">até {reais(c.otimo)}</b>ótimo</span>
		<span><b class="numero">até {reais(c.bom)}</b>bom</span>
		<span><b class="numero">até {reais(c.apertado)}</b>apertado</span>
		<span><b>acima</b>ultrapassou</span>
	</div>
</div>

<style>
	.regua-lance {
		--mu: var(--tx2);
		--forte: var(--tx);
		margin-top: 12px;
	}
	.escuro {
		--mu: var(--placar-mu);
		--forte: var(--placar-tx);
	}
	.zona {
		display: flex;
		align-items: center;
		gap: 8px;
		flex-wrap: wrap;
	}
	.eti {
		font-size: 12.5px;
		font-weight: 800;
		border-radius: 999px;
		padding: 4px 11px;
		white-space: nowrap;
	}
	.eti.z-otimo {
		background: var(--ok-s);
		color: var(--ok-t);
	}
	.eti.z-bom {
		background: #e1f5ea;
		color: #1d7a4d;
	}
	.eti.z-apertado {
		background: var(--av-s);
		color: var(--av-t);
	}
	.eti.z-ultrapassou {
		background: var(--rv-s);
		color: var(--rv-t);
	}
	.txt {
		font-size: 12.5px;
		color: var(--mu);
	}
	.barra {
		position: relative;
		display: flex;
		height: 10px;
		border-radius: 9px;
		margin: 14px 0 6px;
	}
	.barra i {
		display: block;
		height: 100%;
	}
	.barra i:first-child {
		border-radius: 9px 0 0 9px;
	}
	.barra i:nth-child(4) {
		border-radius: 0 9px 9px 0;
	}
	i.z-otimo {
		background: var(--ok);
	}
	i.z-bom {
		background: #7bd3a5;
	}
	i.z-apertado {
		background: var(--av);
	}
	i.z-ultrapassou {
		background: var(--rv);
	}
	.marca {
		position: absolute;
		top: -6px;
		width: 4px;
		height: 22px;
		margin-left: -2px;
		border-radius: 2px;
		background: var(--forte);
		box-shadow: 0 0 0 2px var(--placar, var(--sup));
		transition: left 0.4s;
	}
	.cortes {
		display: grid;
		grid-template-columns: repeat(4, 1fr);
		gap: 4px;
		font-size: 10.5px;
		color: var(--mu);
	}
	.cortes b {
		display: block;
		font-size: 11.5px;
		color: var(--forte);
	}
</style>
