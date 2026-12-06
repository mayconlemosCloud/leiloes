<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { Tom } from './tom.ts';

	let {
		tom = 'neutro',
		ponto = false,
		children
	}: { tom?: Tom; ponto?: boolean; children: Snippet } = $props();
</script>

<span class="eti {tom}" data-tom={tom}>
	{#if ponto}<span class="pt" aria-hidden="true"></span>{/if}
	{@render children()}
</span>

<style>
	.eti {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		font-size: 12.5px;
		font-weight: 700;
		border-radius: var(--raio-pilula);
		padding: 5px 11px;
		white-space: nowrap;
		background: var(--sup2);
		color: var(--tx-eti);
	}
	.pt {
		width: 7px;
		height: 7px;
		border-radius: 50%;
		background: currentColor;
	}
	.ok {
		background: var(--ok-s);
		color: var(--ok-t);
	}
	.aviso {
		background: var(--av-s);
		color: var(--av-t);
	}
	.ruim {
		background: var(--rv-s);
		color: var(--rv-t);
	}
	.marca {
		background: var(--marca-s);
		color: var(--marca-t);
	}
	.vivo {
		background: var(--vivo);
		color: #fff;
		text-transform: uppercase;
		font-size: 11px;
		letter-spacing: 0.06em;
		padding: 4px 10px;
	}
	.vivo .pt {
		animation: pisca 1.2s ease-in-out infinite;
	}
	@keyframes pisca {
		50% {
			opacity: 0.25;
		}
	}
</style>
