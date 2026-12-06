<script lang="ts">
	// Tela Leilões (protótipo v6): o que está ao vivo agora em destaque, depois os próximos e os que
	// já passaram (gravação). É a porta de entrada e o jeito de trocar de leilão: a aba Leilões leva
	// sempre para cá. A equipe tem o "+ Novo leilão".
	import { resolve } from '$app/paths';
	import { api } from '#lib/api/cliente.ts';
	import { conta } from '#modulos/contas';
	import { quando } from '#lib/nucleo/datas.ts';
	import { reais } from '#lib/nucleo/dinheiro.ts';
	import Etiqueta from '#lib/ui/Etiqueta.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	// "Ao vivo": o placar mudou nos últimos 3 minutos.
	type Vivo = { lote: number | null; titulo: string; lance: number | null };
	let vivos = $state<Record<number, Vivo>>({});
	$effect(() => {
		for (const l of data.leiloes)
			api
				.GET('/api/ao-vivo/{leilao_id}/placar', { params: { path: { leilao_id: l.id } } })
				.then(({ data: p }) => {
					if (p?.atualizado_em && Date.now() - Date.parse(p.atualizado_em) < 180_000)
						vivos[l.id] = { lote: p.lote_numero, titulo: p.titulo, lance: p.lance };
				})
				.catch(() => {});
	});

	const hoje = new Date(new Date().toDateString()); // meia-noite de hoje
	const aoVivo = $derived(data.leiloes.filter((l) => vivos[l.id]));
	const proximos = $derived(
		data.leiloes.filter((l) => !vivos[l.id] && (!l.inicio || Date.parse(l.inicio) >= +hoje))
	);
	const passaram = $derived(
		data.leiloes.filter((l) => !vivos[l.id] && l.inicio && Date.parse(l.inicio) < +hoje)
	);
</script>

<header class="topo">
	<h1>Leilões</h1>
	{#if conta.eu.equipe}
		<a class="novo" href={resolve('/cadastro/[[leilao=id]]', {})}>+ Novo leilão</a>
	{/if}
</header>

<div class="corpo">
	{#if aoVivo.length}
		<h2>Ao vivo agora</h2>
		{#each aoVivo as l (l.id)}
			{@const v = vivos[l.id]}
			<a class="vivo" href={resolve('/leilao/[leilao=id]', { leilao: l.id })}>
				<span class="meio">
					<Etiqueta tom="vivo" ponto>Ao vivo</Etiqueta>
					<b>{l.nome || `Leilão ${l.codigo}`}</b>
					<small>
						{v.lote ? `lote ${v.lote}` : 'começando'}{v.titulo ? ` · ${v.titulo}` : ''}{v.lance
							? ` · lance ${reais(v.lance)}`
							: ''}
					</small>
				</span>
				<span class="assistir">Assistir</span>
			</a>
		{/each}
	{/if}

	{#if proximos.length}
		<h2>Próximos</h2>
		<ul class="lista">
			{#each proximos as l (l.id)}
				<li>
					<a href={resolve('/leilao/[leilao=id]', { leilao: l.id })}>
						<span class="meio">
							<b>{l.nome || `Leilão ${l.codigo}`}</b>
							<small>{l.leiloeiro} · {quando(l.inicio)} · {l.lotes} lotes</small>
						</span>
						<span class="seta" aria-hidden="true">›</span>
					</a>
				</li>
			{/each}
		</ul>
	{/if}

	{#if passaram.length}
		<h2>Já passaram <span>(gravação)</span></h2>
		<ul class="lista">
			{#each passaram as l (l.id)}
				<li>
					<a href={resolve('/leilao/[leilao=id]', { leilao: l.id })}>
						<span class="meio">
							<b>{l.nome || `Leilão ${l.codigo}`}</b>
							<small>{l.leiloeiro} · {quando(l.inicio)} · {l.lotes} lotes · ver como foi</small>
						</span>
						<span class="seta" aria-hidden="true">›</span>
					</a>
				</li>
			{/each}
		</ul>
	{/if}

	{#if !data.leiloes.length}
		<p class="vazio">
			Nenhum leilão ainda.{conta.eu.equipe
				? ' Toque em “+ Novo leilão” para cadastrar o primeiro.'
				: ''}
		</p>
	{/if}
</div>

<style>
	.topo {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		padding: calc(14px + env(safe-area-inset-top)) 16px 14px;
		background: var(--sup);
		border-bottom: 1px solid var(--ln);
	}
	h1 {
		font-size: 20px;
		font-weight: 800;
	}
	.novo {
		background: var(--marca);
		color: #fff;
		font-weight: 800;
		font-size: 14px;
		border-radius: var(--raio-pilula);
		padding: 10px 16px;
		text-decoration: none;
		white-space: nowrap;
	}
	.corpo {
		padding: 8px 14px 24px;
		display: flex;
		flex-direction: column;
		gap: 10px;
	}
	h2 {
		margin-top: 10px;
		font-size: 11.5px;
		font-weight: 800;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--tx2);
	}
	h2 span {
		text-transform: none;
		letter-spacing: 0;
		font-weight: 600;
	}
	.vivo {
		display: flex;
		align-items: center;
		gap: 12px;
		background: var(--sup);
		border: 2px solid var(--vivo);
		border-radius: var(--raio-m);
		padding: 14px;
		color: var(--tx);
		text-decoration: none;
	}
	.meio {
		flex: 1;
		min-width: 0;
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		gap: 3px;
	}
	.meio b {
		font-size: 15px;
	}
	.meio small {
		color: var(--tx2);
		font-size: 12.5px;
	}
	.assistir {
		background: var(--marca);
		color: #fff;
		font-weight: 800;
		border-radius: var(--raio-pilula);
		padding: 10px 16px;
	}
	.lista {
		list-style: none;
		background: var(--sup);
		border-radius: var(--raio-m);
		box-shadow: 0 0 0 1px var(--ln);
		overflow: hidden;
	}
	.lista li + li {
		border-top: 1px solid var(--ln);
	}
	.lista a {
		display: flex;
		align-items: center;
		gap: 10px;
		padding: 14px 16px;
		color: var(--tx);
		text-decoration: none;
		min-height: 60px;
	}
	.seta {
		font-size: 22px;
		color: var(--tx3);
	}
	.vazio {
		text-align: center;
		color: var(--tx2);
		padding: 30px 0;
	}
	@media (min-width: 1024px) {
		.topo {
			padding: 22px 40px;
		}
		h1 {
			font-size: 26px;
		}
		.corpo {
			max-width: 960px;
			margin: 0 auto;
			width: 100%;
			padding: 16px 40px 32px;
		}
	}
</style>
