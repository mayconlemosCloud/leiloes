<script lang="ts">
	// "Por quanto você revende" (protótipo aprovado em 06/12: design/prototipo-faixas-revenda.html).
	// Toda conta vem pronta do servidor: aqui só se escolhe qual lance mostrar e se formata.
	// Estreito (celular, ficha): lista. Largo (computador): tabela com as duas contas lado a lado.
	import { resolve } from '$app/paths';
	import { reais, porcento } from '#lib/nucleo/dinheiro.ts';
	import type { Esquema } from '#lib/api/cliente.ts';
	import Etiqueta from '#lib/ui/Etiqueta.svelte';
	import Segmento from '#lib/ui/Segmento.svelte';

	type Revenda = Esquema<'Revenda'>;
	let { revenda, equipe = false }: { revenda: Revenda; equipe?: boolean } = $props();

	type Qual = 'atual' | 'max';
	const temAtual = $derived(revenda.lance_atual != null);
	const temMax = $derived(revenda.lance_max != null);
	let escolha = $state<Qual | null>(null);
	const qual = $derived<Qual>(escolha ?? (temAtual ? 'atual' : 'max'));
	const lance = $derived(qual === 'atual' ? revenda.lance_atual : revenda.lance_max);
	const total = $derived(qual === 'atual' ? revenda.total_atual : revenda.total_max);
	const sobra = (f: Revenda['faixas'][number]) => (qual === 'atual' ? f.sobra_atual : f.sobra_max);

	const PONTO: Record<string, string> = {
		otima: 'p-ot',
		boa: 'p-bo',
		apertada: 'p-ap',
		no_limite: 'p-li'
	};
	const faixaIa = $derived(revenda.faixas.find((f) => f.chave === revenda.faixa_ia));
	const tomEtiqueta = $derived(revenda.etiqueta === 'Estimado' ? 'aviso' : 'ok');
	const sinal = (n: number | null) =>
		n == null ? '—' : (n >= 0 ? '+ ' : '− ') + reais(Math.abs(n));
	const seguro = (u: string | null | undefined) => (u && /^https?:\/\//.test(u) ? u : null);
	const conserto = $derived(revenda.conserto);
	const faixaPecas = $derived(
		conserto?.pecas_min != null
			? reais(conserto.pecas_min) +
					(conserto.pecas_max != null && conserto.pecas_max !== conserto.pecas_min
						? ' a ' + reais(conserto.pecas_max)
						: '')
			: ''
	);
</script>

<section class="revenda" aria-label="Por quanto você revende">
	<h3 class="rot">Por quanto você revende</h3>

	{#if temAtual && temMax}
		<Segmento
			rotulo="Qual lance usar na conta"
			valor={qual}
			opcoes={[
				{ valor: 'atual', nome: `Lance atual ${reais(revenda.lance_atual)}` },
				{ valor: 'max', nome: `Lance máx. ${reais(revenda.lance_max)}` }
			]}
			aoEscolher={(v: Qual) => (escolha = v)}
		/>
	{/if}
	{#if total != null}
		<p class="s">
			{qual === 'atual' ? 'No lance atual' : 'No lance máximo'} ({reais(lance)}) você pagaria
			<b class="numero">{reais(total)}</b> (lance + {porcento(revenda.comissao_pct)} + taxa {reais(
				revenda.taxa
			)}).
		</p>
	{:else}
		<p class="s">Sem lance no site ainda: veja o lance para empatar em cada faixa.</p>
	{/if}

	<!-- estreito: uma linha por faixa -->
	<div class="lista">
		{#each revenda.faixas as f (f.chave)}
			{@const s = sobra(f)}
			<div class="faixa" class:ia={f.chave === revenda.faixa_ia}>
				<span class="nome"><span class="ponto {PONTO[f.chave]}"></span>{f.nome}</span>
				<span class="preco numero">{reais(f.revenda)}</span>
				<span class="como">{f.como} · {f.prazo}</span>
				{#if s != null}
					<span class="sobra numero" class:pos={s >= 0} class:neg={s < 0}>
						{s >= 0 ? 'sobra' : 'falta'}
						{reais(Math.abs(s))}
					</span>
				{:else}<span></span>{/if}
				{#if f.chave === revenda.faixa_ia && revenda.faixa_ia_por_que}
					<span class="emp porque">
						<b>A IA acha que vende aqui:</b>
						{revenda.faixa_ia_por_que}
					</span>
				{/if}
				<span class="emp numero">empata com lance até {reais(f.empata)}</span>
			</div>
		{/each}
		<div class="regua" aria-hidden="true">
			<i class="p-ot"></i><i class="p-bo"></i><i class="p-ap"></i><i class="p-li"></i>
		</div>
		<div class="legenda" aria-hidden="true">
			<span>mais dinheiro, mais tempo</span><span>menos dinheiro, vende já</span>
		</div>
	</div>

	<!-- largo: tabela com as duas contas -->
	<div class="tabela">
		{#if faixaIa}
			<p class="s ia-linha">
				<span class="ponto {PONTO[faixaIa.chave]}"></span>
				<span>
					<b>A IA acha que vende na {faixaIa.nome}</b>{revenda.faixa_ia_por_que
						? `: ${revenda.faixa_ia_por_que}`
						: ''}
				</span>
			</p>
		{/if}
		<table>
			<thead>
				<tr>
					<th>Faixa</th>
					<th>Prazo</th>
					<th class="n">Revende por</th>
					{#if temAtual}<th class="n">Sobra no atual<br />{reais(revenda.lance_atual)}</th>{/if}
					{#if temMax}<th class="n">Sobra no máx.<br />{reais(revenda.lance_max)}</th>{/if}
					<th class="n">Empata com lance</th>
				</tr>
			</thead>
			<tbody>
				{#each revenda.faixas as f (f.chave)}
					<tr class:ia={f.chave === revenda.faixa_ia}>
						<td><span class="nome"><span class="ponto {PONTO[f.chave]}"></span>{f.nome}</span></td>
						<td class="s">{f.prazo}</td>
						<td class="n numero"><b>{reais(f.revenda)}</b></td>
						{#if temAtual}<td
								class="n numero"
								class:pos={(f.sobra_atual ?? 0) >= 0}
								class:neg={(f.sobra_atual ?? 0) < 0}
							>
								{sinal(f.sobra_atual)}
							</td>{/if}
						{#if temMax}<td
								class="n numero"
								class:pos={(f.sobra_max ?? 0) >= 0}
								class:neg={(f.sobra_max ?? 0) < 0}
							>
								{sinal(f.sobra_max)}
							</td>{/if}
						<td class="n numero">{reais(f.empata)}</td>
					</tr>
				{/each}
			</tbody>
		</table>
	</div>

	{#if conserto}
		<p class="aviso">
			Conserto {#if faixaPecas}(peças confirmadas <b class="numero">{faixaPecas}</b>){/if}
			fica fora da conta: sai da sobra acima.{#if conserto.texto}<br /><span>
					{conserto.texto}
				</span>{/if}
		</p>
	{/if}
	{#if revenda.so_otima_sobra}
		<p class="alerta" role="note">
			{qual === 'atual' ? 'No lance atual' : 'No lance máximo do sistema'}, só a faixa <b>Ótima</b>
			dá lucro.{#if faixaIa}
				Na faixa que a IA espera ({faixaIa.nome}), o lance para empatar é
				<b class="numero">{reais(faixaIa.empata)}</b>.{/if}
		</p>
	{/if}

	<div class="origem">
		<h3 class="rot">De onde vêm esses preços</h3>
		<p class="s">
			<Etiqueta tom={tomEtiqueta}>{revenda.etiqueta}</Etiqueta>
			{revenda.explicacao}
		</p>
		{#if revenda.anuncios.length}
			<details>
				<summary>Ver os anúncios ({revenda.anuncios.length}) ›</summary>
				{#each revenda.anuncios as a, i (i)}
					<div class="anun">
						<span>{a.titulo}{a.km != null ? ` · ${a.km.toLocaleString('pt-BR')} km` : ''}</span>
						<b class="numero">{reais(a.preco)}</b>
						<small>
							{a.local || 'local não informado'} · {a.de_leilao ? 'de leilão' : 'comum'}
							{#if seguro(a.link)}
								·
								<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- anúncio externo -->
								<a href={seguro(a.link)} target="_blank" rel="noopener noreferrer">abrir ↗</a>
							{/if}
						</small>
					</div>
				{/each}
			</details>
		{/if}
		{#if equipe}
			<a class="lk" href={resolve('/configuracoes')}>Premissas de revenda ›</a>
		{/if}
	</div>
</section>

<style>
	.revenda {
		container-type: inline-size;
		display: flex;
		flex-direction: column;
		gap: 10px;
	}
	.rot {
		font-size: 11.5px;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--tx2);
		font-weight: 700;
	}
	.s {
		font-size: 13px;
		color: var(--tx2);
		line-height: 1.45;
	}
	.ponto {
		width: 10px;
		height: 10px;
		border-radius: 50%;
		flex: none;
		display: inline-block;
	}
	.p-ot {
		background: var(--ok);
	}
	.p-bo {
		background: #7bd3a5;
	}
	.p-ap {
		background: var(--av);
	}
	.p-li {
		background: var(--rv);
	}
	.pos {
		color: var(--ok-t);
	}
	.neg {
		color: var(--rv-t);
	}
	.nome {
		font-weight: 800;
		display: flex;
		align-items: center;
		gap: 8px;
	}
	.faixa {
		display: grid;
		grid-template-columns: 1fr auto;
		gap: 2px 10px;
		padding: 12px 0;
		border-top: 1px solid var(--ln);
	}
	.faixa:first-child {
		border-top: 0;
	}
	.faixa .nome {
		font-size: 14.5px;
	}
	.faixa .como {
		font-size: 12px;
		color: var(--tx2);
	}
	.faixa .preco {
		font-weight: 800;
		font-size: 15px;
		text-align: right;
	}
	.faixa .sobra {
		font-size: 12.5px;
		font-weight: 700;
		text-align: right;
	}
	.faixa .emp {
		grid-column: 1 / -1;
		font-size: 11.5px;
		color: var(--tx3);
	}
	.faixa .porque {
		color: var(--marca-t);
		font-size: 12px;
	}
	.faixa.ia {
		background: var(--marca-s);
		margin: 0 -12px;
		padding: 12px;
		border-radius: 12px;
		border-top-color: transparent;
	}
	.faixa.ia + .faixa {
		border-top-color: transparent;
	}
	.regua {
		display: flex;
		height: 8px;
		border-radius: 9px;
		overflow: hidden;
		margin-top: 6px;
	}
	.regua i {
		flex: 1;
	}
	.legenda {
		display: flex;
		justify-content: space-between;
		font-size: 11px;
		color: var(--tx3);
		margin-top: 4px;
	}
	.tabela {
		display: none;
	}
	.ia-linha {
		display: flex;
		align-items: center;
		gap: 8px;
		flex-wrap: wrap;
	}
	table {
		width: 100%;
		border-collapse: collapse;
		font-size: 13.5px;
	}
	th {
		text-align: left;
		font-size: 11px;
		letter-spacing: 0.05em;
		text-transform: uppercase;
		color: var(--tx2);
		padding: 8px 10px;
		border-bottom: 1px solid var(--ln2);
	}
	td {
		white-space: nowrap;
		padding: 11px 10px;
		border-bottom: 1px solid var(--ln);
	}
	.n {
		text-align: right;
	}
	tr.ia td {
		background: var(--marca-s);
	}
	@container (min-width: 480px) {
		.lista {
			display: none;
		}
		.tabela {
			display: block;
			overflow-x: auto;
		}
	}
	.aviso,
	.alerta {
		border-radius: 12px;
		padding: 10px 12px;
		font-size: 12.5px;
		line-height: 1.45;
	}
	.aviso {
		background: var(--av-s);
		color: var(--av-t);
	}
	.alerta {
		background: var(--rv-s);
		color: var(--rv-t);
	}
	.origem {
		display: flex;
		flex-direction: column;
		gap: 6px;
		margin-top: 4px;
	}
	summary {
		cursor: pointer;
		font-weight: 700;
		font-size: 13.5px;
		color: var(--marca);
	}
	.anun {
		display: grid;
		grid-template-columns: 1fr auto;
		gap: 2px 8px;
		padding: 9px 0;
		border-top: 1px solid var(--ln);
		font-size: 12.5px;
	}
	.anun small {
		color: var(--tx2);
		grid-column: 1 / -1;
	}
	.anun a,
	.lk {
		color: var(--marca);
		font-weight: 700;
		font-size: 13px;
	}
</style>
