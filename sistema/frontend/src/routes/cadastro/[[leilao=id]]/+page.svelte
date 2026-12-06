<script lang="ts">
	// Cadastro do leilão: só o nome e dois links (vídeo do YouTube e leilão no site do leiloeiro).
	// Leiloeiro, comissão, taxa, lotes e fotos vêm sozinhos: do banco do painel atual se ele já tiver
	// o leilão, senão do site (Freitas, VIP ou Sodré). Leilão que já passou e não tem mais link: a
	// lista "Já estão no painel" traz direto do banco.
	import { goto, invalidateAll } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { FalhaDaApi } from '#lib/api/cliente.ts';
	import { conta } from '#modulos/contas';
	import {
		importarDeNovo,
		noPainel,
		salvarLeilao,
		trazerDoPainel,
		type Guardado
	} from '#modulos/leiloes';
	import Botao from '#lib/ui/Botao.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const a = $derived(data.agenda);

	let nome = $state(''),
		link = $state(''),
		site = $state(''),
		erro = $state(''),
		salvando = $state(false);
	$effect(() => {
		nome = a?.nome ?? '';
		link = a?.link_live ?? '';
		site = a?.link_site ?? '';
	});

	async function salvar(e: SubmitEvent) {
		e.preventDefault();
		erro = '';
		salvando = true;
		try {
			const id = await salvarLeilao({ nome, link_live: link, link_site: site }, a?.leilao_id);
			if (!a) await goto(resolve('/cadastro/[[leilao=id]]', { leilao: id }));
			else await invalidateAll();
		} catch (x) {
			erro = x instanceof FalhaDaApi ? x.message : 'Não consegui salvar. Tente de novo.';
		} finally {
			salvando = false;
		}
	}

	// Enquanto busca os lotes, a tela pergunta o andamento a cada 3 s.
	$effect(() => {
		if (!a?.importando) return;
		const r = setInterval(() => void invalidateAll(), 3000);
		return () => clearInterval(r);
	});
	async function buscarDeNovo() {
		if (!a) return;
		await importarDeNovo(a.leilao_id);
		await invalidateAll();
	}

	// ----- leilões que já estão no banco do painel atual -----
	let guardados = $state<Guardado[]>([]),
		trazendo = $state<number | null>(null);
	$effect(() => {
		if (a || !conta.eu.equipe) return;
		noPainel()
			.then((g) => (guardados = g))
			.catch(() => {});
	});
	async function trazer(g: Guardado) {
		trazendo = g.id;
		try {
			const id = g.ja_trazido ?? (await trazerDoPainel(g.id));
			await goto(resolve('/cadastro/[[leilao=id]]', { leilao: id }));
		} catch (x) {
			erro = x instanceof FalhaDaApi ? x.message : 'Não consegui trazer.';
		} finally {
			trazendo = null;
		}
	}
</script>

<div class="tela">
	<a class="volta" href={resolve('/')}>‹ Leilões</a>
	<h1>{a ? a.nome || 'Leilão' : 'Novo leilão'}</h1>

	{#if !conta.eu.equipe}
		<p class="cartao nota">Só a equipe cadastra leilão. Entre com uma conta da equipe.</p>
	{:else}
		<form class="cartao" onsubmit={salvar} aria-label="Dados do leilão">
			<label>
				<span>Link do leilão no site (Freitas, VIP ou Sodré)</span>
				<input
					bind:value={site}
					inputmode="url"
					required={!a}
					placeholder="https://www.freitasleiloeiro.com.br/…leilaoId=8220"
				/>
			</label>
			<label>
				<span>Link do vídeo no YouTube (live ou gravação)</span>
				<input bind:value={link} inputmode="url" placeholder="https://www.youtube.com/watch?v=…" />
			</label>
			<label>
				<span>Nome (opcional)</span>
				<input bind:value={nome} placeholder="Ex.: Freitas 08/12 – Financeiras" />
			</label>
			<p class="nota">
				Leiloeiro, comissão, taxa, lotes, fichas e fotos vêm sozinhos. Se o painel atual já tem este
				leilão, vem de lá; senão, do site do leiloeiro.
			</p>
			{#if erro}<p class="erro" role="alert">{erro}</p>{/if}
			<Botao type="submit" largo ocupado={salvando}>
				{a ? 'Salvar' : 'Cadastrar e buscar os lotes'}
			</Botao>
		</form>

		{#if a}
			<section class="cartao" aria-label="Lotes">
				<h2>
					Lotes {#if a.importando}<i class="spin" aria-hidden="true"></i>{/if}
				</h2>
				<p class="estado" class:ligado={!a.importando && a.lotes.length > 0}>
					{a.lotes.length} lotes · {a.leiloeiro}
					{#if a.importacao}<small>{a.importacao}</small>{/if}
				</p>
				<div class="acoes">
					<a class="abrir" href={resolve('/leilao/[leilao=id]', { leilao: a.leilao_id })}>
						Abrir o leilão{a.importando ? ' (já dá para ver os lotes)' : ''}
					</a>
					{#if !a.importando}
						<button type="button" class="lk" onclick={buscarDeNovo}>Buscar de novo</button>
					{/if}
				</div>
			</section>
		{:else if guardados.length}
			<section class="cartao" aria-label="Já estão no painel">
				<h2>Já estão no painel atual</h2>
				<p class="nota">
					Não tem mais o link? Traga direto do banco do painel, com lotes, FIPE e taxa.
				</p>
				<ul class="guardados">
					{#each guardados as g (g.id)}
						<li>
							<span class="meio">
								<b>{g.nome}</b>
								<small>
									{g.lotes} lotes{g.data
										? ` · ${g.data.split('-').reverse().join('/')}`
										: ''}{g.video ? ' · tem vídeo' : ''}
								</small>
							</span>
							<button
								type="button"
								class="lk"
								disabled={trazendo !== null}
								onclick={() => trazer(g)}
							>
								{g.ja_trazido ? 'Abrir' : trazendo === g.id ? 'Trazendo…' : 'Trazer'}
							</button>
						</li>
					{/each}
				</ul>
			</section>
		{/if}
	{/if}
</div>

<style>
	.tela {
		padding: 20px 16px 24px;
		display: flex;
		flex-direction: column;
		gap: 16px;
	}
	h1 {
		font-size: 24px;
		font-weight: 800;
		letter-spacing: -0.5px;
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
	label {
		display: flex;
		flex-direction: column;
		gap: 6px;
		font-size: 13px;
		font-weight: 700;
		color: var(--tx2);
		flex: 1;
	}
	input {
		border-radius: 14px;
		border: 0;
		box-shadow: 0 0 0 1px var(--ln2);
		background: var(--sup);
		color: var(--tx);
		font-size: 15px;
	}
	input {
		height: 48px;
		padding: 0 14px;
		min-width: 0;
	}
	input:focus {
		outline: none;
		box-shadow: 0 0 0 2px var(--marca);
	}
	.nota {
		font-size: 12.5px;
		color: var(--tx2);
	}
	.erro {
		border-radius: var(--raio-s);
		padding: 10px 14px;
		font-weight: 600;
		font-size: 13.5px;
	}
	.erro {
		background: var(--rv-s);
		color: var(--rv-t);
	}
	.estado {
		font-weight: 800;
		color: var(--tx2);
		display: flex;
		flex-direction: column;
		gap: 2px;
	}
	.estado.ligado {
		color: var(--ok-t);
	}
	.estado small {
		font:
			11.5px/1.4 ui-monospace,
			monospace;
		color: var(--tx2);
		word-break: break-word;
	}
	.acoes {
		display: flex;
		justify-content: space-between;
		align-items: center;
	}
	.lk {
		background: none;
		border: 0;
		font: inherit;
		font-weight: 700;
		color: var(--marca-t);
		cursor: pointer;
	}
	.guardados {
		list-style: none;
		display: flex;
		flex-direction: column;
	}
	.guardados li {
		display: flex;
		align-items: center;
		gap: 12px;
		padding: 10px 0;
		border-top: 1px solid var(--ln);
	}
	.guardados .meio {
		flex: 1;
		display: flex;
		flex-direction: column;
	}
	.guardados small {
		color: var(--tx2);
		font-size: 12px;
	}
	.volta {
		font-weight: 800;
		color: var(--marca-t);
		text-decoration: none;
	}
	.abrir {
		background: var(--marca);
		color: #fff;
		font-weight: 800;
		border-radius: var(--raio-pilula);
		padding: 11px 16px;
		text-decoration: none;
	}
	.spin {
		display: inline-block;
		width: 12px;
		height: 12px;
		border-radius: 50%;
		border: 2px solid var(--marca);
		border-top-color: transparent;
		animation: gira 0.8s linear infinite;
	}
	@keyframes gira {
		to {
			transform: rotate(360deg);
		}
	}
	@media (min-width: 900px) {
		.tela {
			max-width: 1100px;
			margin: 0 auto;
			padding: 36px;
			display: grid;
			grid-template-columns: 3fr 2fr;
			align-items: start;
			gap: 20px;
		}
		.volta,
		h1 {
			grid-column: 1 / -1;
			font-size: 32px;
		}
	}
</style>
