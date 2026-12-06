<script lang="ts">
	// Lista dos lotes (protótipo v6): Próximos · Favoritos · Todos, e a busca "Ir para o lote"
	// (número, carro ou palavra da ficha). Tocar num lote abre o detalhe.
	import { buscar, trecho, type LoteNaAgenda } from '#modulos/leiloes';
	import { descrever, type Status } from '#modulos/relatorios';
	import { reais } from '#lib/nucleo/dinheiro.ts';
	import type { Snippet } from 'svelte';
	import Etiqueta from '#lib/ui/Etiqueta.svelte';

	let {
		lotes,
		idxAgora,
		favs,
		status,
		subiu = new Set(),
		frescor,
		aoAbrir
	}: {
		lotes: LoteNaAgenda[];
		idxAgora: number;
		favs: ReadonlySet<number>;
		status: Record<number, Status | undefined>;
		/** lotes cujo lance subiu na última atualização (somem ao abrir a ficha). */
		subiu?: ReadonlySet<number>;
		/** a linha "Lances do site às… · Atualizar". */
		frescor?: Snippet;
		aoAbrir: (id: number) => void;
	} = $props();

	type Aba = 'prox' | 'fav' | 'todos';
	let aba = $state<Aba>('prox');
	let consulta = $state('');
	const buscando = $derived(consulta.trim() !== '');

	const passados = $derived(idxAgora > 0 ? idxAgora : 0);
	const lista = $derived(
		buscando
			? buscar(lotes, consulta)
			: aba === 'fav'
				? lotes.filter((l) => favs.has(l.id))
				: aba === 'todos'
					? lotes
					: lotes.slice(Math.max(0, idxAgora + 1))
	);
	function falta(i: number) {
		if (idxAgora < 0) return '';
		const n = i - idxAgora;
		return n === 0
			? 'passando agora'
			: n < 0
				? 'já passou'
				: n === 1
					? 'é o próximo'
					: `em ${n} lotes`;
	}
	const posicao = $derived(new Map(lotes.map((l, i) => [l.id, i])));
</script>

<section class="lista" aria-label="Lotes do leilão">
	<label class="busca">
		<span aria-hidden="true">⌕</span>
		<span class="so-leitor">Ir para o lote</span>
		<input
			type="search"
			bind:value={consulta}
			placeholder="Ir para o lote: número, carro ou palavra"
			enterkeyhint="search"
		/>
	</label>

	{#if !buscando}
		<div class="abas" role="tablist" aria-label="Quais lotes">
			{#each [['prox', 'Próximos'], ['fav', `Favoritos · ${favs.size}`], ['todos', `Todos · ${lotes.length}`]] as [v, nome] (v)}
				<button
					type="button"
					role="tab"
					aria-selected={aba === v}
					class:on={aba === v}
					onclick={() => (aba = v as Aba)}
				>
					{nome}
				</button>
			{/each}
		</div>
		{@render frescor?.()}
	{:else}
		<p class="dica">
			{lista.length}
			{lista.length === 1 ? 'lote achado' : 'lotes achados'} · toque para ver o detalhe
		</p>
	{/if}

	<ol class="itens">
		{#each lista as lote (lote.id)}
			{@const st = status[lote.id]}
			{@const tr = buscando ? trecho(lote.descricao, consulta) : null}
			{@const i = posicao.get(lote.id) ?? 0}
			<li>
				<button
					type="button"
					class="item"
					class:agora={i === idxAgora}
					class:mudou={subiu.has(lote.id)}
					onclick={() => aoAbrir(lote.id)}
				>
					<span class="num numero">{lote.numero}</span>
					{#if lote.fotos[0]}
						<img class="th" src={lote.fotos[0]} alt="" loading="lazy" />
					{:else}
						<span class="th sem" aria-hidden="true"></span>
					{/if}
					<span class="meio">
						<span class="t">
							{lote.titulo}{lote.ano ? ` ${lote.ano}` : ''}{#if favs.has(lote.id)}<span
									class="estrela"
									aria-label="favorito"
								>
									★
								</span>{/if}
						</span>
						<span class="s numero">
							{#if aba === 'fav' && !buscando && falta(i)}{falta(i)} ·
							{/if}{lote.lance_inicial
								? `${lote.ja_tem_lance ? 'lance' : 'inicial'} ${reais(lote.lance_inicial)}`
								: 'sem lance'}{#if subiu.has(lote.id)}<span class="subiu">
									↑ subiu
								</span>{/if}{lote.fipe ? ` · FIPE ${reais(lote.fipe)}` : ''}{lote.lance_maximo
								? ` · máx ${reais(lote.lance_maximo)}`
								: ''}
						</span>
						{#if st?.estado === 'gerando' || st?.estado === 'falhou'}<small class="s">
								{descrever(st).detalhe}
							</small>{/if}
						{#if tr}<span class="trecho">“{tr.antes}<mark>{tr.achado}</mark>{tr.depois}”</span>{/if}
					</span>
					{#if st && st.estado !== 'sem_relatorio'}
						<Etiqueta tom={descrever(st).tom}>{descrever(st).titulo}</Etiqueta>
					{:else}
						<span class="seta" aria-hidden="true">›</span>
					{/if}
				</button>
			</li>
		{:else}
			<li class="vazio">
				{buscando
					? `Nenhum lote com “${consulta}”.`
					: aba === 'fav'
						? 'Nenhum favorito ainda. Toque na ★ de um lote para marcar.'
						: 'Sem lotes aqui.'}
			</li>
		{/each}
	</ol>

	{#if !buscando && aba === 'prox' && passados > 0}
		<p class="passaram">
			{passados}
			{passados === 1 ? 'lote já passou' : 'lotes já passaram'} ·
			<button type="button" class="lk" onclick={() => (aba = 'todos')}>ver todos</button>
		</p>
	{/if}
</section>

<style>
	.lista {
		display: flex;
		flex-direction: column;
		gap: 10px;
		min-width: 0;
	}
	.busca {
		display: flex;
		align-items: center;
		gap: 8px;
		background: var(--sup);
		border-radius: 14px;
		padding: 0 12px;
		box-shadow: 0 0 0 1px var(--ln);
		color: var(--tx2);
	}
	.busca:focus-within {
		box-shadow: 0 0 0 2px var(--marca);
	}
	.busca input {
		flex: 1;
		min-width: 0;
		height: 46px;
		border: 0;
		background: none;
		color: var(--tx);
		font-size: 15px;
		outline: none;
	}
	.item.mudou {
		animation: mudou 3s ease-out;
	}
	@keyframes mudou {
		from {
			background: var(--ok-s);
		}
	}
	.subiu {
		display: inline-flex;
		font-size: 11px;
		font-weight: 800;
		border-radius: 999px;
		padding: 1px 7px;
		margin-left: 6px;
		background: var(--ok-s);
		color: var(--ok-t);
	}
	.abas {
		display: flex;
		background: var(--sup-alta);
		border-radius: 14px;
		padding: 3px;
		gap: 2px;
	}
	.abas button {
		flex: 1;
		border: 0;
		background: none;
		border-radius: 11px;
		padding: 10px 4px;
		font-weight: 700;
		font-size: 13px;
		color: var(--tx2);
		cursor: pointer;
		white-space: nowrap;
	}
	.abas button.on {
		background: var(--sup);
		color: var(--tx);
		box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2);
	}
	.itens {
		list-style: none;
		background: var(--sup);
		border-radius: var(--raio-m);
		box-shadow: 0 0 0 1px var(--ln);
		overflow: hidden;
	}
	li + li {
		border-top: 1px solid var(--ln);
	}
	.item {
		width: 100%;
		display: flex;
		align-items: center;
		gap: 10px;
		padding: 10px 12px;
		border: 0;
		background: none;
		color: var(--tx);
		text-align: left;
		cursor: pointer;
		min-height: 60px;
	}
	.item.agora {
		background: var(--marca-s);
	}
	.num {
		width: 32px;
		flex: none;
		text-align: center;
		font-weight: 800;
		font-size: 15px;
		color: var(--tx3);
	}
	.th {
		width: 54px;
		height: 42px;
		flex: none;
		border-radius: 10px;
		object-fit: cover;
		background: var(--semfoto);
	}
	.meio {
		flex: 1;
		min-width: 0;
		display: flex;
		flex-direction: column;
		gap: 2px;
	}
	.t {
		font-weight: 700;
		font-size: 14px;
	}
	.s {
		font-size: 12px;
		color: var(--tx2);
	}
	.estrela {
		color: var(--av);
	}
	.trecho {
		font-size: 12px;
		color: var(--tx2);
	}
	mark {
		background: var(--realce);
		color: var(--realce-tx);
		border-radius: 3px;
		padding: 0 2px;
	}
	.seta {
		font-size: 22px;
		color: var(--tx3);
	}
	.vazio,
	.dica,
	.passaram {
		text-align: center;
		font-size: 13px;
		color: var(--tx2);
		padding: 14px;
	}
	.dica,
	.passaram {
		padding: 2px;
	}
	.lk {
		background: none;
		border: 0;
		font: inherit;
		font-weight: 700;
		color: var(--marca-t);
		cursor: pointer;
	}
</style>
