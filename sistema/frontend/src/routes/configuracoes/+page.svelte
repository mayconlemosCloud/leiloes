<script lang="ts">
	// Configurações da equipe: hoje, qual IA faz a análise completa e a pesquisa de preço.
	import { resolve } from '$app/paths';
	import { conta } from '#modulos/contas';
	import { ConfigIA } from '#modulos/configuracoes';
</script>

<div class="tela">
	<a class="volta" href={resolve('/conta')}>← Minha conta</a>
	<h1>Configurações da IA</h1>
	<p class="s">
		A IA que olha as fotos, pesquisa na internet e escreve a Análise completa (e a pesquisa de preço
		de mercado).
	</p>
	{#if conta.eu.equipe}
		<ConfigIA />
	{:else if conta.carregada}
		<p class="s">Só a equipe mexe aqui.</p>
	{/if}
</div>

<style>
	.tela {
		padding: calc(24px + env(safe-area-inset-top)) 16px 16px;
		display: flex;
		flex-direction: column;
		gap: 12px;
		max-width: 640px;
	}
	h1 {
		font-size: 24px;
		font-weight: 800;
		letter-spacing: -0.4px;
	}
	.s {
		font-size: 14px;
		color: var(--tx2);
	}
	.volta {
		font-size: 14px;
		color: var(--marca);
	}
</style>
