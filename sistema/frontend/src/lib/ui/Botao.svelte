<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { HTMLButtonAttributes } from 'svelte/elements';

	type Props = HTMLButtonAttributes & {
		variante?: 'cheio' | 'tonal' | 'liso';
		pequeno?: boolean;
		largo?: boolean;
		/** Mostra que está trabalhando e impede o clique duplo. */
		ocupado?: boolean;
		children: Snippet;
	};

	let {
		variante = 'cheio',
		pequeno = false,
		largo = false,
		ocupado = false,
		type = 'button',
		disabled,
		children,
		...resto
	}: Props = $props();
</script>

<button
	{...resto}
	{type}
	class="bt {variante}"
	class:pequeno
	class:largo
	disabled={disabled || ocupado}
	aria-busy={ocupado}
>
	{#if ocupado}<span class="roda" aria-hidden="true"></span>{/if}
	{@render children()}
</button>

<style>
	.bt {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		gap: 8px;
		height: 52px;
		padding: 0 22px;
		border-radius: var(--raio-pilula);
		border: 0;
		font-weight: 700;
		font-size: 15.5px;
		cursor: pointer;
		white-space: nowrap;
	}
	.pequeno {
		height: 38px;
		padding: 0 14px;
		font-size: 13.5px;
	}
	.largo {
		width: 100%;
	}
	.cheio {
		background: var(--marca);
		color: #fff;
		box-shadow: 0 6px 16px color-mix(in srgb, var(--marca) 35%, transparent);
	}
	.tonal {
		background: var(--marca-s);
		color: var(--marca-t);
	}
	.liso {
		background: transparent;
		color: var(--tx);
	}
	.bt:disabled {
		cursor: default;
		opacity: 0.6;
	}
	.roda {
		width: 16px;
		height: 16px;
		border-radius: 50%;
		border: 2px solid currentColor;
		border-right-color: transparent;
		animation: gira 0.8s linear infinite;
	}
	@keyframes gira {
		to {
			transform: rotate(1turn);
		}
	}
</style>
