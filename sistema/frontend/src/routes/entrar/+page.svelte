<script lang="ts">
	// Porta de entrada: primeiro a pessoa entra na conta; depois vai direto para o leilão.
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import { FalhaDaApi } from '#lib/api/cliente.ts';
	import { conta } from '#modulos/contas';
	import Botao from '#lib/ui/Botao.svelte';

	let usuario = $state(''),
		senha = $state(''),
		ocupado = $state(false),
		erro = $state('');

	// Só volta para caminho do próprio app (nunca para outro site).
	const volta = $derived.by(() => {
		const v = page.url.searchParams.get('volta') ?? '';
		return v.startsWith('/') && !v.startsWith('//') && !v.startsWith('/entrar') ? v : '';
	});

	$effect(() => {
		if (conta.carregada && conta.eu.logado) void ir();
	});
	async function ir() {
		// eslint-disable-next-line svelte/no-navigation-without-resolve -- caminho conferido acima
		await goto(volta || resolve('/'), { replaceState: true });
	}

	async function entrar(e: SubmitEvent) {
		e.preventDefault();
		erro = '';
		ocupado = true;
		try {
			await conta.entrar(usuario, senha);
		} catch (x) {
			erro = x instanceof FalhaDaApi ? x.message : 'Não deu para entrar agora.';
		} finally {
			ocupado = false;
		}
	}
</script>

<div class="tela">
	<header class="topo">
		<p class="rot">Leilão ao vivo</p>
		<h1>Saiba na hora quanto você pagaria e se ainda sobra.</h1>
	</header>

	<form class="cartao" onsubmit={entrar} aria-label="Entrar">
		<h2>Entrar</h2>
		<label>
			<span>Usuário</span>
			<input bind:value={usuario} autocomplete="username" required />
		</label>
		<label>
			<span>Senha</span>
			<input type="password" bind:value={senha} autocomplete="current-password" required />
		</label>
		{#if erro}<p class="erro" role="alert">{erro}</p>{/if}
		<Botao type="submit" largo {ocupado}>Entrar</Botao>
	</form>
</div>

<style>
	.tela {
		min-height: 100dvh;
		display: flex;
		flex-direction: column;
	}
	.topo {
		background: var(--topo);
		padding: calc(56px + env(safe-area-inset-top)) 22px 64px;
		display: flex;
		flex-direction: column;
		gap: 10px;
	}
	.rot {
		font-size: 11px;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--placar-mu);
	}
	h1 {
		color: #fff;
		font-size: 26px;
		font-weight: 800;
		letter-spacing: -0.5px;
		line-height: 1.2;
	}
	.cartao {
		margin: -36px 16px 24px;
		background: var(--sup);
		border-radius: var(--raio-g);
		padding: 20px 18px;
		display: flex;
		flex-direction: column;
		gap: 14px;
		box-shadow:
			var(--sombra),
			0 0 0 1px var(--ln);
	}
	h2 {
		font-size: 18px;
		font-weight: 800;
	}
	label {
		display: flex;
		flex-direction: column;
		gap: 6px;
		font-size: 13px;
		font-weight: 700;
		color: var(--tx2);
	}
	input {
		height: 48px;
		border-radius: 14px;
		border: 0;
		box-shadow: 0 0 0 1px var(--ln2);
		background: var(--sup);
		color: var(--tx);
		padding: 0 14px;
		font-size: 15px;
	}
	input:focus {
		outline: none;
		box-shadow: 0 0 0 2px var(--marca);
	}
	.erro {
		background: var(--rv-s);
		color: var(--rv-t);
		border-radius: var(--raio-s);
		padding: 10px 14px;
		font-weight: 600;
		font-size: 13.5px;
	}
	@media (min-width: 900px) {
		.tela {
			max-width: 460px;
			margin: 0 auto;
			justify-content: center;
		}
		.topo {
			border-radius: var(--raio-g) var(--raio-g) 0 0;
			padding-top: 40px;
		}
	}
</style>
