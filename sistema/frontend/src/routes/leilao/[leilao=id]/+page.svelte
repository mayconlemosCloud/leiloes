<script lang="ts">
	// Tela do leilão (protótipo v6): ao vivo + lotes numa tela só.
	// Celular: vídeo e placar em cima, lista embaixo, detalhe numa folha por cima.
	// Computador: vídeo e placar à esquerda; à direita a lista, que dá lugar ao detalhe.
	// O estado (placar, favoritos, relatórios, lote aberto) mora aqui; as peças só mostram.
	import { invalidateAll } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { PlacarAoVivo } from '#modulos/ao-vivo';
	import { conta } from '#modulos/contas';
	import { favoritar, FrescorLances } from '#modulos/leiloes';
	import {
		carregarRelatorio,
		RevendaAoVivo,
		descrever,
		RelatoriosDosLotes,
		StatusRelatorio,
		type Cortes,
		type RelatorioCompleto
	} from '#modulos/relatorios';
	import { quando } from '#lib/nucleo/datas.ts';
	import AoVivo from '#lib/telas/AoVivo.svelte';
	import Ficha from './Ficha.svelte';
	import Lista from './Lista.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const agenda = $derived(data.agenda);

	let placar = $state.raw<PlacarAoVivo | null>(null);
	const leilaoId = $derived(agenda.leilao_id); // recarregar a agenda não recria o placar
	$effect(() => {
		const p = new PlacarAoVivo(leilaoId);
		placar = p;
		void p.iniciar();
		return () => p.parar();
	});
	const agora = $derived(placar?.atual ?? null);
	const idxAgora = $derived(
		agora?.lote_numero == null ? -1 : agenda.lotes.findIndex((l) => l.numero === agora.lote_numero)
	);
	const loteAgora = $derived(idxAgora >= 0 ? agenda.lotes[idxAgora] : null);

	const relatorios = new RelatoriosDosLotes();
	$effect(() =>
		relatorios.acompanhar(
			agenda.lotes.map((l) => l.id),
			conta.eu.canal_pessoal
		)
	);
	async function pedir(id: number) {
		await relatorios.pedir(id);
		await conta.carregar();
	}

	// Relatórios prontos da pessoa (margem e riscos), carregados quando precisa.
	let completos = $state<Record<number, RelatorioCompleto | null>>({});
	let versoesCarregadas: Record<number, number> = {};
	function garantirRelatorio(id: number | null | undefined) {
		const st = id ? relatorios.porLote[id] : undefined;
		if (!id || !st?.meu || st.estado !== 'pronto' || versoesCarregadas[id] === st.versao) return;
		const versao = st.versao;
		versoesCarregadas[id] = versao;
		carregarRelatorio(id)
			.then((r) => {
				if (relatorios.porLote[id]?.versao === versao) completos[id] = r;
			})
			.catch(() => {
				delete versoesCarregadas[id];
			});
	}
	$effect(() => garantirRelatorio(loteAgora?.id));

	// Faixa do placar: do relatório pago, se a pessoa tem; senão a análise sem IA do painel.
	const relAgora = $derived(loteAgora ? completos[loteAgora.id] : null);
	const doPainel = $derived(
		!relAgora?.margem && !!loteAgora?.lance_otimo && !!loteAgora?.lance_maximo
	);
	const cortes = $derived<Cortes | null>(
		relAgora?.margem
			? { rapido: relAgora.margem.corte_rapido, sem_pressa: relAgora.margem.corte_sem_pressa }
			: doPainel && loteAgora
				? { rapido: loteAgora.lance_otimo!, sem_pressa: loteAgora.lance_maximo! }
				: null
	);

	// Calculadora ao vivo (sem IA): faixas de lance e sobra, a cada lance novo da live.
	const revendaAgora = new RevendaAoVivo();
	$effect(() =>
		revendaAgora.seguir(loteAgora?.id, placar?.atual?.lance ?? loteAgora?.lance_inicial)
	);

	// Favoritos: mudam na hora ao tocar na estrela.
	let favs = $derived<ReadonlySet<number>>(
		new Set(agenda.lotes.filter((l) => l.favorito).map((l) => l.id))
	);
	async function estrela(id: number) {
		const fica = await favoritar(id);
		favs = new Set(fica ? [...favs, id] : [...favs].filter((x) => x !== id));
	}

	// Lote aberto no detalhe.
	let aberto = $state<number | null>(null);

	// Lances da lista: os que subiram na última atualização ficam marcados até a ficha ser aberta.
	let subiu = $state<ReadonlySet<number>>(new Set());
	async function lancesAtualizados(novos: number[]) {
		if (novos.length) subiu = new Set([...subiu, ...novos]);
		await invalidateAll();
	}
	$effect(() => {
		const id = aberto;
		if (id != null && subiu.has(id)) subiu = new Set([...subiu].filter((x) => x !== id));
	});
	const sel = $derived(agenda.lotes.find((l) => l.id === aberto) ?? null);
	$effect(() => garantirRelatorio(aberto));
	function falta(id: number) {
		if (idxAgora < 0) return '';
		const n = agenda.lotes.findIndex((l) => l.id === id) - idxAgora;
		return n === 0
			? 'passando agora'
			: n < 0
				? 'já passou'
				: n === 1
					? 'é o próximo'
					: `em ${n} lotes`;
	}
</script>

<header class="topo">
	<a class="volta" href={resolve('/')}>‹ Leilões</a>
	<div class="titulo">
		<h1>{agenda.nome || `Leilão ${agenda.codigo}`}</h1>
		<p>{agenda.leiloeiro} · {quando(agenda.inicio)} · {agenda.lotes.length} lotes</p>
	</div>
	{#if conta.eu.equipe}
		<a class="equipe" href={resolve('/cadastro/[[leilao=id]]', { leilao: agenda.leilao_id })}>
			Links e leitor
		</a>
	{/if}
</header>

{#each agenda.lotes.filter((l) => relatorios.pedindo === l.id || ['na_fila', 'gerando', 'falhou'].includes(relatorios.porLote[l.id]?.estado)) as ativo (ativo.id)}
	<section
		class="atividade"
		class:travada={relatorios.porLote[ativo.id]?.travado ||
			relatorios.porLote[ativo.id]?.estado === 'falhou'}
		role="status"
	>
		<strong>
			Análise completa · Lote {ativo.numero}{relatorios.porLote[ativo.id]
				? ` · ${descrever(relatorios.porLote[ativo.id]).titulo}`
				: ''}
		</strong>
		<span>
			{relatorios.pedindo === ativo.id
				? 'Enviando pedido…'
				: descrever(relatorios.porLote[ativo.id]).detalhe}
		</span>
		{#if relatorios.porLote[ativo.id]?.estado === 'falhou'}
			<button class="ver-falha" onclick={() => (aberto = ativo.id)}>Abrir ficha do lote</button>
		{/if}
	</section>
{/each}
{#if agenda.importando}
	<p class="importando" role="status">{agenda.importacao}</p>
{/if}

<div class="corpo" class:com-detalhe={!!sel}>
	<div class="esq">
		{#if agenda.link_live}
			<AoVivo
				{agenda}
				{placar}
				lote={loteAgora}
				{cortes}
				{doPainel}
				revenda={revendaAgora.dados}
				favorito={!!loteAgora && favs.has(loteAgora.id)}
				aoFavoritar={() => loteAgora && estrela(loteAgora.id)}
				aoDetalhes={() => (aberto = loteAgora?.id ?? null)}
			/>
		{:else}
			<p class="sem-video">
				Este leilão ainda não tem vídeo. Quando a live começar, cole o link em “Links e leitor” e o
				placar aparece aqui.
			</p>
		{/if}
	</div>

	<div class="dir">
		<div class="lista-wrap">
			{#if relatorios.erro}<p class="erro" role="alert">{relatorios.erro}</p>{/if}
			<Lista
				lotes={agenda.lotes}
				{idxAgora}
				{favs}
				status={relatorios.porLote}
				{subiu}
				aoAbrir={(id: number) => (aberto = id)}
			>
				{#snippet frescor()}
					<FrescorLances
						leilaoId={agenda.leilao_id}
						lancesEm={agenda.lances_em}
						pode={agenda.atualiza_lances}
						leiloeiro={agenda.leiloeiro}
						aoAtualizar={lancesAtualizados}
					/>
				{/snippet}
			</Lista>
		</div>
		{#if sel}
			<Ficha
				lote={sel}
				quando={falta(sel.id)}
				edital={agenda.link_edital}
				site={sel.link || agenda.link_site}
				favorito={favs.has(sel.id)}
				podeFavoritar={conta.eu.logado}
				equipe={conta.eu.equipe}
				aberta={true}
				placar={sel.id === loteAgora?.id ? agora : null}
				relatorio={relatorios.porLote[sel.id]?.estado === 'pronto'
					? (completos[sel.id] ?? null)
					: null}
				aoFavoritar={() => estrela(sel.id)}
				aoFechar={() => (aberto = null)}
				aoMudarFotos={() => invalidateAll()}
			>
				{#snippet frescor()}
					<FrescorLances
						leilaoId={agenda.leilao_id}
						lancesEm={agenda.lances_em}
						pode={agenda.atualiza_lances}
						automatico={false}
						aoAtualizar={lancesAtualizados}
					/>
				{/snippet}
				{#snippet status()}
					<StatusRelatorio
						loteId={sel.id}
						status={relatorios.porLote[sel.id]}
						logado={conta.eu.logado}
						equipe={conta.eu.equipe}
						pedindo={relatorios.pedindo === sel.id}
						aoPedir={() => pedir(sel.id)}
						aoRefazer={(p: string) => relatorios.refazer(sel.id, p)}
					/>
				{/snippet}
			</Ficha>
		{/if}
	</div>
</div>

<style>
	.ver-falha {
		background: transparent;
		color: inherit;
		text-decoration: underline;
		border: 0;
		padding: 0;
		justify-self: start;
		cursor: pointer;
	}
	.atividade {
		margin: 8px 16px;
		padding: 12px 16px;
		display: grid;
		gap: 3px;
		border-inline-start: 4px solid var(--marca);
		border-radius: var(--raio-s);
		background: var(--marca-s);
		color: var(--marca-t);
		font-size: 14px;
	}
	.atividade.travada {
		border-inline-start-color: var(--rv-t, #c53030);
		background: var(--rv-s);
		color: var(--rv-t);
	}
	.topo {
		display: flex;
		align-items: center;
		gap: 10px;
		padding: calc(10px + env(safe-area-inset-top)) 14px 10px;
		background: var(--sup);
		border-bottom: 1px solid var(--ln);
	}
	.volta {
		font-weight: 800;
		color: var(--marca-t);
		text-decoration: none;
		white-space: nowrap;
		padding: 8px 4px;
	}
	.titulo {
		flex: 1;
		min-width: 0;
	}
	h1 {
		font-size: 15px;
		font-weight: 800;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.titulo p {
		font-size: 11.5px;
		color: var(--tx2);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.equipe {
		font-size: 12px;
		font-weight: 700;
		color: var(--marca-t);
		white-space: nowrap;
	}
	.importando {
		margin: 10px 14px 0;
		background: var(--marca-s);
		color: var(--marca-t);
		border-radius: var(--raio-s);
		padding: 10px 12px;
		font-size: 13px;
		font-weight: 600;
	}
	.corpo {
		padding: 0 14px 16px;
		display: flex;
		flex-direction: column;
		gap: 14px;
	}
	.esq,
	.dir,
	.lista-wrap {
		display: flex;
		flex-direction: column;
		gap: 10px;
		min-width: 0;
	}
	.sem-video {
		margin-top: 14px;
		background: var(--sup);
		border-radius: var(--raio-m);
		box-shadow: 0 0 0 1px var(--ln);
		padding: 14px 16px;
		color: var(--tx2);
		font-size: 13.5px;
	}
	.erro {
		background: var(--rv-s);
		color: var(--rv-t);
		border-radius: var(--raio-s);
		padding: 10px 14px;
		font-weight: 600;
		font-size: 13.5px;
	}
	@media (min-width: 1024px) {
		.topo {
			padding: 14px 24px;
		}
		h1 {
			font-size: 18px;
		}
		.corpo {
			display: grid;
			grid-template-columns: minmax(0, 1.6fr) minmax(360px, 1fr);
			align-items: start;
			gap: 20px;
			padding: 18px 24px 24px;
			max-width: 1600px;
			margin: 0 auto;
		}
		.esq {
			position: sticky;
			top: 18px;
		}
		.dir {
			position: sticky;
			top: 18px;
			max-height: calc(100dvh - 36px);
			overflow-y: auto;
		}
		.com-detalhe .lista-wrap {
			display: none;
		}
	}
</style>
