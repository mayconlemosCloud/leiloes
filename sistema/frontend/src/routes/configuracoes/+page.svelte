<script lang="ts">
	// Configurações da equipe: qual IA faz a análise completa e as premissas das faixas de revenda.
	import { resolve } from '$app/paths';
	import { conta } from '#modulos/contas';
	import { ConfigIA, Premissas } from '#modulos/configuracoes';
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
		<h2 id="premissas">Premissas de revenda</h2>
		<p class="s">
			Os números que montam as faixas “Por quanto você revende” do relatório. Tudo editável; vale na
			hora para todos os relatórios.
		</p>
		<Premissas />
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
	h2 {
		font-size: 20px;
		font-weight: 800;
		margin-top: 18px;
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
