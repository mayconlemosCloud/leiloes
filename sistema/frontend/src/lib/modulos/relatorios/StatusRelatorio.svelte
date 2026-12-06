<script lang="ts">
	// Etiqueta + o que a IA está fazendo + o botão certo para o momento. Mesma peça na agenda e no ao vivo.
	import { resolve } from '$app/paths';
	import Botao from '#lib/ui/Botao.svelte';
	import Etiqueta from '#lib/ui/Etiqueta.svelte';
	import { descrever, ha, podePedir, type StatusRelatorio } from './estados.ts';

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

	// protótipo v6: as etapas feitas (✓), a de agora girando, a barra, o tempo e quem está fazendo
	const VISIVEIS = 5;
	const andando = $derived(status?.estado === 'na_fila' || status?.estado === 'gerando');
	const etapas = $derived(status?.etapas ?? []);
	const antigas = $derived(etapas.slice(0, Math.max(0, etapas.length - VISIVEIS)));
	const recentes = $derived(etapas.slice(-VISIVEIS));

	// relógio da tela: o "há 2 min" anda sozinho enquanto a análise roda
	let relogio = $state(Date.now());
	$effect(() => {
		if (!andando) return;
		const t = setInterval(() => (relogio = Date.now()), 1000);
		return () => clearInterval(t);
	});
	const tempo = $derived(
		status?.estado === 'gerando' && status.comecou_em
			? `começou ${ha(status.comecou_em, relogio)} · costuma levar 2 a 6 min`
			: status?.estado === 'na_fila' && status.pedido_em
				? `pedido ${ha(status.pedido_em, relogio)}`
				: ''
	);
</script>

<div class="status" data-estado={status?.estado ?? 'sem_relatorio'}>
	{#if d && status?.estado !== 'sem_relatorio'}
		<div class="linha">
			<Etiqueta tom={d.tom} ponto>{d.titulo}</Etiqueta>
			{#if status?.estado === 'pronto'}
				<a href={resolve('/relatorio/[lote=id]', { lote: loteId })}>Ver análise</a>
			{/if}
		</div>
		{#if andando || (status?.estado === 'falhou' && etapas.length)}
			<ol class="etapas" aria-label="Etapas da análise">
				{#if antigas.length}
					<li>
						<details>
							<summary>+ {antigas.length} etapa{antigas.length > 1 ? 's' : ''} antes</summary>
							<ol class="etapas">
								{#each antigas as e, i (i)}<li class="feita">✓ {e}</li>{/each}
							</ol>
						</details>
					</li>
				{/if}
				{#each recentes as e, i (i)}<li class="feita">✓ {e}</li>{/each}
				{#if andando}
					<li class="atual" class:travado={status?.travado} aria-live="polite">
						{#if status?.travado}<span aria-hidden="true">⚠</span>{:else}<i
								class="giro"
								aria-hidden="true"
							></i>{/if}
						{d.detalhe}
					</li>
				{/if}
			</ol>
		{/if}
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
		{#if !andando && d.detalhe}<p class="detalhe" class:ruim={d.tom === 'ruim'} aria-live="polite">
				{d.detalhe}
			</p>{/if}
		{#if status?.ia || tempo}
			<p class="mu">
				{status?.ia
					? (status.estado === 'pronto' ? 'Feita por ' : 'Fazendo: ') + status.ia
					: ''}{status?.ia && tempo ? ' · ' : ''}{tempo}
			</p>
		{/if}
		{#if andando && !status?.travado}
			<p class="mu">Pode fechar a ficha: o andamento continua aparecendo na lista de lotes.</p>
		{/if}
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
				{status?.estado === 'falhou' || status?.travado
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
	.detalhe.ruim {
		color: var(--rv-t, #c53030);
	}
	.mu {
		font-size: 12px;
		color: var(--tx2);
	}
	.etapas {
		list-style: none;
		margin: 2px 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: 4px;
		font-size: 13px;
		width: 100%;
	}
	.etapas .feita {
		color: var(--tx2);
	}
	.etapas .atual {
		display: flex;
		align-items: flex-start;
		gap: 8px;
		font-weight: 700;
		color: var(--tx);
	}
	.etapas .atual.travado {
		color: var(--rv-t, #c53030);
	}
	summary {
		cursor: pointer;
		color: var(--tx2);
		font-size: 12.5px;
	}
	.giro {
		flex: none;
		width: 12px;
		height: 12px;
		margin-top: 3px;
		border-radius: 50%;
		border: 2px solid var(--sup3);
		border-top-color: var(--marca);
		animation: giro 0.9s linear infinite;
	}
	@keyframes giro {
		to {
			transform: rotate(360deg);
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.giro {
			animation: none;
		}
	}
	a {
		font-size: 13.5px;
	}
</style>
