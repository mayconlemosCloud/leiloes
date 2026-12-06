<script lang="ts">
	import '@fontsource-variable/plus-jakarta-sans';
	import '#lib/estilo/tokens.css';
	import '#lib/estilo/base.css';
	import favicon from '#lib/assets/favicon.svg';
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import { conta } from '#modulos/contas';
	import { aparencia } from '#lib/nucleo/tema.svelte.ts';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();

	// Uma vez ao abrir: aplica o tema escolhido e descobre quem é a pessoa (liga o tempo real).
	onMount(() => {
		aparencia().aplicar();
		conta.carregar().catch(() => {
			/* sem servidor agora: cada tela mostra o próprio aviso */
		});
	});

	const caminho = $derived(page.url.pathname);
	const naEntrada = $derived(caminho.startsWith('/entrar'));

	// Sem conta, tudo começa pela tela Entrar (e volta para onde a pessoa ia).
	$effect(() => {
		if (!conta.carregada || conta.eu.logado || naEntrada) return;
		const volta = caminho === '/' ? '' : `?volta=${encodeURIComponent(caminho + page.url.search)}`;
		// eslint-disable-next-line svelte/no-navigation-without-resolve -- só acrescenta ?volta
		void goto(resolve('/entrar') + volta, { replaceState: true });
	});
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
	<title>Leilões</title>
</svelte:head>

{#snippet item(href: string, nome: string, ativo: boolean)}
	<!-- href já vem do resolve() -->
	<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -->
	<a {href} class:on={ativo} aria-current={ativo ? 'page' : undefined}>
		<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
			{#if nome === 'Ao vivo'}
				<circle cx="12" cy="12" r="3" fill="currentColor" />
				<path
					d="M7.8 7.8a6 6 0 0 0 0 8.4M16.2 7.8a6 6 0 0 1 0 8.4M4.9 4.9a10 10 0 0 0 0 14.2M19.1 4.9a10 10 0 0 1 0 14.2"
				/>
			{:else if nome === 'Leilões'}
				<path d="M8 6h12M8 12h12M8 18h12" /><circle
					cx="4"
					cy="6"
					r="1"
					fill="currentColor"
				/><circle cx="4" cy="12" r="1" fill="currentColor" /><circle
					cx="4"
					cy="18"
					r="1"
					fill="currentColor"
				/>
			{:else}
				<circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" />
			{/if}
		</svg>
		<small>{nome}</small>
	</a>
{/snippet}

<div class="app" class:sem-nav={naEntrada}>
	<main>{@render children()}</main>

	{#if !naEntrada}<nav class="nav" aria-label="Principal">
			{@render item(resolve('/'), 'Leilões', !caminho.startsWith('/conta'))}
			{@render item(resolve('/conta'), 'Minha conta', caminho.startsWith('/conta'))}
		</nav>{/if}
</div>

<style>
	.app {
		max-width: 480px; /* mobile first; o layout de computador é ativado no breakpoint abaixo */
		width: 100%;
		margin: 0 auto;
		min-height: 100dvh;
		display: flex;
		flex-direction: column;
	}
	main {
		flex: 1;
		padding-bottom: 88px;
	}
	.nav {
		position: fixed;
		bottom: 0;
		left: 50%;
		transform: translateX(-50%);
		width: min(100%, 480px);
		display: flex;
		justify-content: space-around;
		padding: 8px 18px calc(10px + env(safe-area-inset-bottom));
		background: var(--sup);
		border-top: 1px solid var(--ln);
		z-index: 10;
	}
	.nav a {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 2px;
		padding: 6px 18px;
		border-radius: 16px;
		font-size: 11.5px;
		font-weight: 700;
		color: var(--tx3);
		text-decoration: none;
	}
	.nav svg {
		fill: none;
		stroke: currentColor;
		stroke-width: 2;
		stroke-linecap: round;
	}
	.sem-nav main {
		padding-bottom: 0;
	}
	.nav a.on {
		color: var(--marca-t);
		background: var(--marca-s);
	}
	@media (min-width: 900px) {
		.app {
			max-width: none;
			margin: 0;
			padding-left: 80px;
		}
		.app.sem-nav {
			padding-left: 0;
		}
		main {
			width: min(100%, 1600px);
			min-height: 100dvh;
			margin: 0 auto;
			padding-bottom: 32px;
		}
		.nav {
			inset: 0 auto 0 0;
			transform: none;
			width: 80px;
			flex-direction: column;
			justify-content: flex-start;
			gap: 12px;
			padding: 24px 8px;
			border-top: 0;
			border-right: 1px solid var(--ln);
		}
		.nav a {
			width: 64px;
			min-height: 64px;
			display: flex;
			flex-direction: column;
			align-items: center;
			justify-content: center;
			padding: 8px;
			border-radius: 16px;
			text-align: center;
			font-size: 11.5px;
		}
	}
</style>
