<script lang="ts">
	// Etiqueta + o que a IA está fazendo + o botão certo para o momento. Mesma peça na agenda e no ao vivo.
	import { resolve } from '$app/paths';
	import Botao from '#lib/ui/Botao.svelte';
	import Etiqueta from '#lib/ui/Etiqueta.svelte';
	import { descrever, podePedir, type StatusRelatorio } from './estados.ts';

	let {
		loteId,
		status,
		logado,
		equipe = false,
		pedindo,
		aoPedir,
		aoRefazer
	}: {
		loteId: number;
		status: StatusRelatorio | undefined;
		logado: boolean;
		/** a equipe (admin) não usa crédito */
		equipe?: boolean;
		pedindo: boolean;
		aoPedir: () => void;
		/** só a equipe: refazer a análise pronta (com o que conferir de novo, opcional) */
		aoRefazer?: (pergunta: string) => void;
	} = $props();

	let revisar = $state(false),
		pergunta = $state('');

	const d = $derived(status ? descrever(status) : null);
</script>

<div class="status" data-estado={status?.estado ?? 'sem_relatorio'}>
	{#if d && status?.estado !== 'sem_relatorio'}
		<div class="linha">
			<Etiqueta tom={d.tom} ponto>{d.titulo}</Etiqueta>
			{#if status?.estado === 'pronto'}
				<a href={resolve('/relatorio/[lote=id]', { lote: loteId })}>Ver análise</a>
			{/if}
		</div>
		{#if d.progresso !== null}
			<div
				class="barra"
				role="progressbar"
				aria-label="Andamento da análise"
				aria-valuemin={0}
				aria-valuemax={100}
				aria-valuenow={Math.round(d.progresso * 100)}
			>
				<span style:width="{d.progresso * 100}%"></span>
			</div>
		{/if}
		{#if d.detalhe}<p class="detalhe" aria-live="polite">{d.detalhe}</p>{/if}
	{/if}

	{#if status?.estado === 'pronto' && equipe && aoRefazer}
		{#if revisar}
			<label class="rev">
				<span>O que conferir de novo? (opcional)</span>
				<textarea
					bind:value={pergunta}
					rows="2"
					maxlength="1000"
					placeholder="Ex.: olhe de novo o para-brisa e o preço da peça"></textarea>
			</label>
			<div class="linha">
				<Botao
					variante="tonal"
					pequeno
					ocupado={pedindo}
					onclick={() => {
						aoRefazer(pergunta);
						revisar = false;
						pergunta = '';
					}}
				>
					Refazer agora
				</Botao>
				<button type="button" class="lk" onclick={() => (revisar = false)}>Cancelar</button>
			</div>
		{:else}
			<button type="button" class="lk" onclick={() => (revisar = true)}>
				Refazer análise completa
			</button>
		{/if}
	{/if}

	{#if podePedir(status)}
		{#if logado}
			<Botao variante="tonal" pequeno ocupado={pedindo} onclick={aoPedir}>
				{status?.estado === 'falhou'
					? 'Tentar de novo'
					: equipe
						? 'Análise completa com IA'
						: 'Análise completa com IA · 1 crédito'}
			</Botao>
		{:else}
			<a href={resolve('/conta')}>Entre para pedir análise</a>
		{/if}
	{/if}
</div>

<style>
	.status {
		display: flex;
		flex-direction: column;
		gap: 6px;
		align-items: flex-start;
	}
	.linha {
		display: flex;
		align-items: center;
		gap: 10px;
	}
	.barra {
		width: 100%;
		height: 6px;
		border-radius: 99px;
		background: var(--sup3);
		overflow: hidden;
	}
	.barra span {
		display: block;
		height: 100%;
		background: var(--marca);
		transition: width 0.3s ease;
	}
	.rev {
		display: flex;
		flex-direction: column;
		gap: 4px;
		width: 100%;
		font-size: 12.5px;
		color: var(--tx2);
	}
	.rev textarea {
		width: 100%;
		font: inherit;
		font-size: 13.5px;
		padding: 8px 10px;
		border-radius: var(--raio, 10px);
		border: 1px solid var(--borda, #444);
		background: var(--sup2, transparent);
		color: var(--tx);
	}
	.lk {
		background: none;
		border: 0;
		padding: 0;
		color: var(--marca);
		font: inherit;
		font-size: 13.5px;
		cursor: pointer;
	}
	.detalhe {
		font-size: 12.5px;
		color: var(--tx2);
	}
	a {
		font-size: 13.5px;
	}
</style>
