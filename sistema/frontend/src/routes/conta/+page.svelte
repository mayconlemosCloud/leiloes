<script lang="ts">
	// Minha conta: entrar/sair, créditos e Aparência (Automático, Claro ou Escuro).
	import { resolve } from '$app/paths';
	import { FalhaDaApi } from '#lib/api/cliente.ts';
	import { conta } from '#modulos/contas';
	import { ESCOLHAS_DE_TEMA, type EscolhaDeTema } from '#lib/nucleo/tema.ts';
	import { aparencia } from '#lib/nucleo/tema.svelte.ts';
	import Botao from '#lib/ui/Botao.svelte';
	import Segmento from '#lib/ui/Segmento.svelte';

	const tema = aparencia();
	let usuario = $state('');
	let senha = $state('');
	let ocupado = $state(false);
	let erro = $state('');

	async function entrar(evento: SubmitEvent) {
		evento.preventDefault();
		erro = '';
		ocupado = true;
		try {
			await conta.entrar(usuario, senha);
			senha = '';
		} catch (e) {
			erro = e instanceof FalhaDaApi ? e.message : 'Não deu para entrar agora.';
		} finally {
			ocupado = false;
		}
	}

	async function sair() {
		ocupado = true;
		try {
			await conta.sair();
		} finally {
			ocupado = false;
		}
	}
</script>

<div class="tela">
	<h1>Minha conta</h1>

	{#if conta.eu.logado}
		<section class="cartao" aria-label="Sua conta">
			<p class="nome">{conta.eu.nome}</p>
			<p class="numero creditos">
				<b>{conta.eu.saldo}</b>
				{conta.eu.saldo === 1 ? 'crédito' : 'créditos'} de análise
			</p>
			<Botao variante="tonal" {ocupado} onclick={sair}>Sair</Botao>
			{#if conta.eu.equipe}
				<a href={resolve('/configuracoes')}>
					Configurações da IA (Claude ou ChatGPT, modelo e chave)
				</a>
			{/if}
		</section>
	{:else}
		<form class="cartao" onsubmit={entrar} aria-label="Entrar">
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
	{/if}

	<section class="cartao" aria-labelledby="aparencia">
		<h2 id="aparencia">Aparência</h2>
		<Segmento
			rotulo="Tema"
			opcoes={ESCOLHAS_DE_TEMA}
			valor={tema.escolha}
			aoEscolher={(e: EscolhaDeTema) => tema.escolher(e)}
		/>
		<p class="nota">
			{tema.escolha === 'automatico'
				? 'Segue o celular: escuro quando ele estiver no modo escuro.'
				: tema.escolha === 'escuro'
					? 'Bom para o escurinho: menos luz na cara durante a live.'
					: 'Sempre claro.'}
		</p>
	</section>
</div>

<style>
	.tela {
		padding: calc(24px + env(safe-area-inset-top)) 16px 16px;
		display: flex;
		flex-direction: column;
		gap: 12px;
	}
	h1 {
		font-size: 24px;
		font-weight: 800;
		letter-spacing: -0.4px;
	}
	h2 {
		font-size: 15px;
		font-weight: 800;
	}
	.cartao {
		background: var(--sup);
		border-radius: var(--raio-m);
		padding: 14px 16px;
		display: flex;
		flex-direction: column;
		gap: 12px;
		box-shadow: 0 0 0 1px var(--ln);
	}
	.nome {
		font-weight: 800;
		font-size: 17px;
	}
	.creditos {
		color: var(--tx2);
	}
	.creditos b {
		color: var(--tx);
		font-size: 20px;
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
	.nota {
		font-size: 12.5px;
		color: var(--tx2);
	}
	@media (min-width: 900px) {
		.tela {
			max-width: 1100px;
			margin: 0 auto;
			padding: 36px;
			display: grid;
			grid-template-columns: repeat(2, minmax(0, 1fr));
			align-content: start;
			align-items: start;
			gap: 20px;
		}
		h1 {
			grid-column: 1 / -1;
			font-size: 32px;
		}
		.cartao {
			padding: 22px 24px;
		}
	}
</style>
