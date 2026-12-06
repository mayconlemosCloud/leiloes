<script lang="ts">
	import { onMount } from 'svelte';
	import { resolve } from '$app/paths';
	import { Placar } from '#modulos/ao-vivo';
	import { leituraNoTempo } from '#modulos/ao-vivo';
	import { reais } from '#lib/nucleo/dinheiro.ts';
	import type { PageProps } from './$types';
	let { data }: PageProps = $props();
	let quadro = $state<HTMLIFrameElement>();
	type Player = { getCurrentTime(): number; mute(): void; playVideo(): void; destroy(): void };
	type YouTube = {
		Player: new (
			el: HTMLIFrameElement,
			options: {
				events: {
					onReady(e: { target: Player }): void;
					onError(): void;
					onAutoplayBlocked(): void;
				};
			}
		) => Player;
	};
	let local = $state(false);
	let pausado = $state(false);
	const duracao = $derived(data.gravacao.eventos.at(-1)?.[0] ?? 0);
	let segundo = $state(0),
		aviso = $state('');
	const evento = $derived(leituraNoTempo(data.gravacao.eventos, segundo));
	const lote = $derived(data.gravacao.lotes.find((l) => l.lote === evento?.[1]));
	const proximos = $derived(
		data.gravacao.lotes.filter((l) => l.lote > (evento?.[1] ?? 0)).slice(0, 4)
	);
	const placar = $derived(
		evento
			? {
					leilao_id: data.id,
					canal: '',
					lote_id: null,
					lote_numero: evento[1],
					titulo: lote?.titulo ?? '',
					lance: evento[2],
					fase: evento[3],
					versao: 0,
					atualizado_em: null,
					comissao: null,
					comissao_pct: null,
					taxa: lote?.taxa ?? null,
					pagaria: null,
					quadro_em: null,
					video_t: null
				}
			: null
	);
	let origem = $state('');
	onMount(() => {
		origem = window.location.origin;
	});
	$effect(() => {
		const el = quadro;
		const video = data.gravacao.video;
		if (!el || !video) return;
		let player: Player | undefined;
		let pronto = false;
		let ativo = true;
		segundo = 0;
		aviso = '';
		local = false;
		pausado = false;
		const fallback = () => {
			if (!ativo) return;
			local = true;
			aviso = 'Vídeo indisponível. Exibindo os lances pela linha do tempo gravada.';
		};
		if (!document.querySelector('script[src="https://www.youtube.com/iframe_api"]')) {
			const script = document.createElement('script');
			script.src = 'https://www.youtube.com/iframe_api';
			document.head.append(script);
		}
		const limite = window.setTimeout(fallback, 12000);
		let anterior = performance.now();
		const relogio = window.setInterval(() => {
			const agora = performance.now();
			const intervalo = (agora - anterior) / 1000;
			anterior = agora;
			if (local) {
				if (!pausado) segundo = Math.min(segundo + intervalo, duracao);
				return;
			}
			const yt = (window as Window & { YT?: YouTube }).YT;
			if (!player && yt?.Player) {
				player = new yt.Player(el, {
					events: {
						onReady(e) {
							if (!ativo || local) return;
							clearTimeout(limite);
							pronto = true;
							e.target.mute();
							e.target.playVideo();
						},
						onError: fallback,
						onAutoplayBlocked() {
							if (ativo) aviso = 'Use o botão de reprodução do vídeo para continuar.';
						}
					}
				});
			}
			if (pronto && player) segundo = player.getCurrentTime() || 0;
		}, 250);
		return () => {
			ativo = false;
			clearInterval(relogio);
			clearTimeout(limite);
		};
	});
</script>

<svelte:head><title>{data.gravacao.nome} · Ao vivo</title></svelte:head>
<div class="tela">
	<header>
		<a href={resolve('/')}>← Leilões</a>
		<h1>{data.gravacao.nome}</h1>
	</header>
	<div class="principal">
		{#if origem}{#key data.gravacao.video}<iframe
					hidden={local}
					bind:this={quadro}
					id="video"
					title="Gravação do leilão"
					src={'https://www.youtube.com/embed/' +
						data.gravacao.video +
						'?enablejsapi=1&autoplay=1&mute=1&playsinline=1&origin=' +
						encodeURIComponent(origem)}
					allow="autoplay; encrypted-media; fullscreen"
					allowfullscreen
				></iframe>{/key}{/if}
		{#if aviso}<p role="alert">{aviso}</p>{/if}
		{#if local}<section>
				<h2>Linha do tempo dos lances</h2>
				<input
					aria-label="Posição na gravação"
					type="range"
					min="0"
					max={duracao}
					bind:value={segundo}
				/>
				<button onclick={() => (pausado = !pausado)}>{pausado ? 'Continuar' : 'Pausar'}</button>
			</section>{/if}
		<Placar {placar} modo="gravacao" />
	</div>
	<aside>
		{#if lote}<section>
				<h2>Ficha do lote {lote.lote}</h2>
				<strong>{lote.titulo}</strong>{#if lote.fipe}<p>
						FIPE {reais(lote.fipe)}
					</p>{/if}{#if lote.revenda != null}<p>Facilidade de revenda ? {lote.revenda}</p>{/if}
				{#if lote.lance_maximo != null}<p>
						Lance máximo da análise {reais(lote.lance_maximo)}
					</p>{/if}
				{#if lote.opiniao}<p>{lote.opiniao}</p>{/if}
			</section>{/if}
		<section>
			<h2>Próximos lotes</h2>
			{#each proximos as l (l.lote)}<p>{l.lote} · {l.titulo}</p>{/each}
		</section>
	</aside>
</div>

<style>
	.tela {
		display: grid;
		gap: 16px;
		padding: 20px;
	}
	.principal,
	aside {
		display: grid;
		align-content: start;
		gap: 14px;
		min-width: 0;
	}
	header {
		grid-column: 1/-1;
	}
	h1 {
		font-size: clamp(21px, 3vw, 32px);
		margin-top: 8px;
	}
	iframe {
		width: 100%;
		aspect-ratio: 16/9;
		border: 0;
		border-radius: var(--raio-m);
		background: #17161b;
	}
	section {
		background: var(--sup);
		border: 1px solid var(--ln);
		border-radius: var(--raio-m);
		padding: 18px;
	}
	h2 {
		font-size: 17px;
		margin-bottom: 8px;
	}
	p {
		margin-top: 8px;
	}
	@media (min-width: 900px) {
		.tela {
			grid-template-columns: minmax(0, 1.6fr) minmax(280px, 1fr);
			padding: 32px;
		}
	}
</style>
