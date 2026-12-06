<script lang="ts">
	// Bloco ao vivo da tela do leilão (protótipo v6): vídeo, placar compacto com Detalhes e o botão
	// do site. O estado (placar, favoritos, relatórios) é da página; aqui só mostra e avisa.
	import { Placar, type PlacarAoVivo } from '#modulos/ao-vivo';
	import { conta } from '#modulos/contas';
	import { leitor, type Agenda, type LoteNaAgenda } from '#modulos/leiloes';
	import {
		MargemNoPlacar,
		ReguaDeLance,
		SeComprar,
		type Cortes,
		type Revenda
	} from '#modulos/relatorios';
	import { codigoVideo } from '#modulos/ao-vivo';

	let {
		agenda,
		placar,
		lote,
		cortes,
		doPainel,
		revenda = null,
		favorito,
		aoFavoritar,
		aoDetalhes
	}: {
		agenda: Agenda;
		placar: PlacarAoVivo | null;
		lote: LoteNaAgenda | null;
		cortes: Cortes | null;
		doPainel: boolean;
		/** calculadora ao vivo: faixas de lance (ótimo, bom, apertado, ultrapassou). */
		revenda?: Revenda | null;
		favorito: boolean;
		aoFavoritar: () => void;
		aoDetalhes: () => void;
	} = $props();

	const agora = $derived(placar?.atual ?? null);
	const video = $derived(codigoVideo(agenda.link_live));
	const site = $derived(lote?.link || agenda.link_site);

	// ---- o leitor segue o vídeo que a pessoa está vendo ----
	// Liga sozinho quando o vídeo toca. Na gravação, se a pessoa pular ou pausar e o placar ficar mais de
	// 10 s longe do ponto do vídeo, o leitor recomeça no ponto certo. Só a equipe liga o leitor.
	type Player = {
		getCurrentTime(): number;
		getPlayerState(): number;
		getVideoData(): { isLive?: boolean };
		destroy(): void;
	};
	let quadro = $state<HTMLIFrameElement>();
	let aviso = $state('');
	// só o número do leilão: quando a agenda é recarregada (ex.: depois de uma análise) o objeto muda,
	// mas o player NÃO pode ser recriado (destroy() tira o vídeo da tela).
	const leilaoId = $derived(agenda.leilao_id);
	const equipe = $derived(conta.eu.equipe);
	$effect(() => {
		const el = quadro;
		const id = leilaoId;
		if (!el || !equipe) return;
		let player: Player | undefined;
		let ultimoReinicio = 0,
			pausadoDesde = 0,
			parado = false;
		const w = window as unknown as {
			YT?: { Player: new (el: HTMLIFrameElement, o: object) => Player };
			onYouTubeIframeAPIReady?: () => void;
		};
		const criar = () => (player = new w.YT!.Player(el, {}));
		if (w.YT?.Player) criar();
		else {
			w.onYouTubeIframeAPIReady = criar;
			if (!document.querySelector('script[src="https://www.youtube.com/iframe_api"]')) {
				const s = document.createElement('script');
				s.src = 'https://www.youtube.com/iframe_api';
				document.head.append(s);
			}
		}
		const passo = async () => {
			if (!player?.getPlayerState) return;
			const estado = player.getPlayerState(); // 1 = tocando, 2 = pausado
			const aoVivo = !!player.getVideoData?.().isLive;
			if (estado === 2 && !aoVivo) {
				// pausou a gravação: o leitor para junto (senão o placar segue sozinho)
				if (pausadoDesde === 0) pausadoDesde = Date.now();
				if (Date.now() - pausadoDesde > 4000 && !parado) {
					parado = true;
					await leitor.desligar(id).catch(() => {});
					aviso = 'Vídeo pausado: o leitor parou junto.';
				}
				return;
			}
			pausadoDesde = 0;
			if (estado !== 1) return;
			const t = player.getCurrentTime();
			const s = await leitor.situacao(id).catch(() => null);
			if (!s) return;
			const vt = placar?.atual?.video_t;
			const longe = !aoVivo && vt != null && Math.abs(vt - t) > 6;
			if (s.ligado && !longe) return (aviso = '');
			// o leitor tinha sido ligado e morreu: dizer, senão o placar fica parado no último carro
			// como se fosse ao vivo (06/12: travou num Versa com um caminhão na tela).
			const caiu = !s.ligado && ultimoReinicio > 0 && !parado;
			if (caiu) aviso = 'O leitor da live parou. Religando… o placar mostra a última leitura.';
			if (!parado && Date.now() - ultimoReinicio < 15000) return;
			parado = false;
			ultimoReinicio = Date.now();
			if (s.ligado) await leitor.desligar(id);
			if (!caiu)
				aviso = aoVivo
					? 'Ligando o leitor da live…'
					: `Leitor indo para ${Math.floor(t / 60)} min do vídeo…`;
			await leitor
				.ligar(id, t.toFixed(1), '', Date.now() / 1000)
				.catch(() => (aviso = 'Não consegui ligar o leitor.'));
		};
		const r = setInterval(() => void passo(), 3000);
		return () => {
			clearInterval(r);
			player?.destroy?.();
		};
	});
</script>

<div class="ao-vivo">
	{#if video}
		<div class="video">
			<iframe
				bind:this={quadro}
				src="https://www.youtube.com/embed/{video}?autoplay=1&mute=1&playsinline=1&enablejsapi=1"
				title="Vídeo do leilão"
				allow="autoplay; encrypted-media; picture-in-picture"
				allowfullscreen
			></iframe>
		</div>
	{/if}

	<Placar placar={agora} modo={placar?.modo ?? 'consultando'}>
		{#snippet canto()}
			{#if lote}
				<button
					type="button"
					class="estrela"
					class:on={favorito}
					aria-pressed={favorito}
					aria-label="Favorito"
					disabled={!conta.eu.logado}
					onclick={aoFavoritar}
				>
					★
				</button>
			{/if}
		{/snippet}
		{#snippet margem()}
			{#if revenda}<ReguaDeLance {revenda} escuro />
			{:else if cortes}<MargemNoPlacar lance={agora?.lance ?? null} {cortes} {doPainel} />
			{:else if lote}<p class="sem-analise">
					Sem análise para este lote{lote.fipe ? '' : ' (FIPE não achada)'}.
				</p>{/if}
		{/snippet}
		{#snippet rodape()}
			{#if lote || site}
				<div class="rodape">
					{#if site}
						<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- site do leiloeiro -->
						<a class="site" href={site} target="_blank" rel="noopener noreferrer">
							{lote ? `Abrir lote ${lote.numero} no site ↗` : 'Abrir no site ↗'}
						</a>
					{/if}
					{#if lote}<button type="button" class="detalhes" onclick={aoDetalhes}>
							Detalhes ›
						</button>{/if}
				</div>
			{/if}
		{/snippet}
	</Placar>

	{#if revenda && lote}
		<div class="cartao-compra"><SeComprar loteId={lote.id} {revenda} /></div>
	{/if}

	{#if aviso}<p class="aviso" role="status">{aviso}</p>{/if}
	{#if placar?.erro}<p class="aviso" role="alert">{placar.erro} Tentando de novo…</p>{/if}
</div>

<style>
	.cartao-compra {
		background: var(--sup);
		border-radius: var(--raio-m);
		box-shadow: 0 0 0 1px var(--ln);
		padding: 14px;
	}
	.ao-vivo {
		display: flex;
		flex-direction: column;
		gap: 10px;
		min-width: 0;
	}
	.video {
		position: sticky;
		top: 0;
		z-index: 4;
		aspect-ratio: 16 / 9;
		background: #000;
		margin: 0 -14px;
	}
	.video iframe {
		width: 100%;
		height: 100%;
		border: 0;
		display: block;
	}
	.estrela {
		background: none;
		border: 0;
		font-size: 22px;
		line-height: 1;
		color: var(--placar-mu);
		cursor: pointer;
		padding: 4px;
	}
	.estrela.on {
		color: var(--av);
	}
	.sem-analise {
		margin-top: 8px;
		font-size: 12px;
		color: var(--placar-mu);
	}
	.rodape {
		display: flex;
		gap: 8px;
		margin-top: 12px;
	}
	.detalhes {
		background: #fff;
		color: #18161f;
		border: 0;
		border-radius: var(--raio-pilula);
		padding: 9px 16px;
		font-weight: 800;
		font-size: 13.5px;
		cursor: pointer;
		min-height: 40px;
	}
	.aviso {
		font-size: 12.5px;
		color: var(--tx2);
	}
	.site {
		flex: 1;
		display: flex;
		align-items: center;
		justify-content: center;
		text-align: center;
		background: var(--marca);
		color: #fff;
		font-weight: 800;
		font-size: 13.5px;
		border-radius: var(--raio-pilula);
		padding: 9px 14px;
		min-height: 40px;
		text-decoration: none;
	}
	@media (min-width: 1024px) {
		/* o vídeo encolhe para caber placar e botão do site sem rolar (telas baixas de notebook) */
		.video {
			position: static;
			margin: 0 auto;
			width: min(100%, calc((100dvh - 440px) * 16 / 9));
			min-width: 320px;
			border-radius: var(--raio-g);
			overflow: hidden;
		}
	}
</style>
