<script lang="ts">
	// O placar do ao vivo (design v5). Mostra o lance e explica o "você pagaria" parcela por parcela.
	// A margem (faixa verde/amarela/vermelha) é de outro módulo: chega pronta pelo trecho `margem`.
	import type { Snippet } from 'svelte';
	import { porcento, reais } from '#lib/nucleo/dinheiro.ts';
	import type { Modo } from '#lib/nucleo/tempo-real.svelte.ts';
	import Etiqueta from '#lib/ui/Etiqueta.svelte';
	import type { Placar } from './placar-ao-vivo.svelte.ts';

	let {
		placar,
		modo,
		margem,
		canto,
		rodape
	}: {
		placar: Placar | null;
		modo: Modo | 'gravacao';
		margem?: Snippet;
		/** Fica no canto de cima (ex.: estrela). Sem ele, mostra se é ao vivo. */
		canto?: Snippet;
		/** Linha de baixo do placar (ex.: botão Detalhes). */
		rodape?: Snippet;
	} = $props();

	// Relógio da tela: diz de quantos segundos atrás é o quadro que o leitor leu.
	// O player do YouTube costuma estar 10 a 30 s ATRÁS da live: o placar vem antes do vídeo, e isso
	// é bom para dar lance (o lance no site do leiloeiro é na hora). A pessoa só precisa saber disso.
	let agora = $state(Date.now());
	$effect(() => {
		const r = setInterval(() => (agora = Date.now()), 1000);
		return () => clearInterval(r);
	});
	const idade = $derived(
		placar?.quadro_em
			? Math.max(0, Math.round((agora - Date.parse(placar.quadro_em)) / 1000))
			: null
	);
	function relogio(s: number) {
		const h = Math.floor(s / 3600),
			m = Math.floor((s % 3600) / 60),
			ss = Math.floor(s % 60);
		return (h ? `${h}:${String(m).padStart(2, '0')}` : `${m}`) + `:${String(ss).padStart(2, '0')}`;
	}
</script>

<section class="placar" aria-label="Placar ao vivo">
	<div class="topo">
		<span class="rot">
			{placar?.lote_numero != null ? `Lote ${placar.lote_numero}` : 'Ao vivo'}
			{#if idade != null && idade <= 20}· lido há {idade} s{/if}
			{#if idade == null && placar?.video_t != null}· gravação em {relogio(placar.video_t)}{/if}
		</span>
		{#if canto}
			{@render canto()}
		{:else if modo === 'ao-vivo'}
			<Etiqueta tom="vivo" ponto>Ao vivo</Etiqueta>
		{:else if modo === 'gravacao'}
			<span class="consulta">Gravação</span>
		{:else}
			<span
				class="consulta"
				title="Sem conexão em tempo real: a tela pergunta ao servidor a cada 2 segundos."
			>
				Atualiza a cada 2 s
			</span>
		{/if}
	</div>

	{#if placar?.lote_numero == null}
		<p class="espera">Esperando o próximo lote entrar na live…</p>
	{:else}
		<h2 class="titulo">{placar.titulo || 'Lote fora da agenda'}</h2>
		<div class="linha-lance">
			<p class="lance numero" aria-live="polite">
				{placar.lance == null ? 'Sem lance' : reais(placar.lance)}
			</p>
			{#if placar.pagaria != null}
				<p class="pagaria" title="Lance + {porcento(placar.comissao_pct)} do leiloeiro + taxa">
					<span>Você pagaria</span>
					<b class="numero">{reais(placar.pagaria)}</b>
				</p>
			{/if}
		</div>

		{@render margem?.()}

		{#if placar.fase}<p class="fase">{placar.fase}</p>{/if}
	{/if}

	{#if idade != null && idade > 20}
		<p class="sinc velho" role="status">
			Última leitura há {idade} s: o leitor pode ter parado.
		</p>
	{:else if idade != null}
		<p class="sinc">O placar vem uns segundos antes do vídeo do YouTube.</p>
	{/if}
	{@render rodape?.()}
</section>

<style>
	.placar {
		background: var(--placar);
		color: var(--placar-tx);
		border-radius: var(--raio-g);
		padding: 16px 18px 14px;
		box-shadow: var(--sombra);
		border: 1px solid var(--placar-borda);
	}
	.topo {
		display: flex;
		justify-content: space-between;
		align-items: center;
	}
	.rot {
		font-size: 11px;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--placar-mu);
	}
	.consulta {
		font-size: 11.5px;
		font-weight: 600;
		color: var(--placar-mu);
	}
	.titulo {
		font-size: 16px;
		font-weight: 700;
		margin-top: 2px;
		opacity: 0.95;
	}
	.lance {
		white-space: nowrap;
		font-size: 44px;
		font-weight: 800;
		letter-spacing: -1.5px;
		line-height: 1.1;
		margin: 4px 0 8px;
	}
	.linha-lance {
		display: flex;
		justify-content: space-between;
		align-items: flex-end;
		gap: 12px;
		margin: 4px 0 10px;
	}
	.linha-lance .lance {
		margin: 0;
	}
	.pagaria {
		display: flex;
		flex-direction: column;
		align-items: flex-end;
		font-size: 11px;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--placar-mu);
		padding-bottom: 6px;
	}
	.pagaria b {
		color: var(--placar-tx);
		font-size: 20px;
		font-weight: 800;
		letter-spacing: -0.3px;
		text-transform: none;
	}
	.espera {
		margin: 18px 0 8px;
		color: var(--placar-mu);
	}
	.sinc {
		margin-top: 8px;
		font-size: 11.5px;
		color: var(--placar-mu);
	}
	.sinc.velho {
		color: var(--av);
		font-weight: 600;
	}
	.fase {
		margin-top: 10px;
		font-size: 12px;
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		color: var(--placar-mu);
	}
</style>
