<script lang="ts">
	// A análise completa: por quanto revende (4 faixas, conta do servidor) e o que a IA achou.
	import { reaisComCentavos } from '#lib/nucleo/dinheiro.ts';
	import { quando } from '#lib/nucleo/datas.ts';
	import Etiqueta from '#lib/ui/Etiqueta.svelte';
	import { conta } from '#modulos/contas';
	import { ConversaDoLote, RevendaFaixas } from '#modulos/relatorios';
	import type { Tom } from '#lib/ui/tom.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	// relatório antigo (sem faixas) ainda mostra a margem de duas faixas
	const revenda = $derived(data.relatorio.revenda);
	const margem = $derived(revenda ? null : data.relatorio.margem);

	const TOM_DO_ACHADO: Record<string, Tom> = { bom: 'ok', aviso: 'aviso', ruim: 'ruim' };
	const p = $derived(data.relatorio.parecer);
	const tomVeredito = (v: string): Tom =>
		/^(vale|bom|compr)/i.test(v) ? 'ok' : /^(evit|n[ãa]o|fuja)/i.test(v) ? 'ruim' : 'aviso';
	const real = (n: number) => 'R$ ' + Math.round(n).toLocaleString('pt-BR');
	const host = (u: string) => {
		try {
			return new URL(u).hostname.replace(/^www\./, '');
		} catch {
			return 'link';
		}
	};
	const seguro = (u: string | null | undefined) => (u && /^https?:\/\//.test(u) ? u : null);

	// "Perguntar" em cada bloco (protótipo design/prototipo-perguntar-analise.html)
	let bloco = $state<string | null>(null);
</script>

{#snippet perg(chave: string, nome: string)}
	<button
		type="button"
		class="perg"
		class:on={bloco === chave}
		aria-label="Perguntar sobre {nome}"
		onclick={() => (bloco = chave)}
	>
		💬 Perguntar
	</button>
{/snippet}

<div class="tela" class:com-conversa={bloco}>
	<button type="button" class="voltar" onclick={() => history.back()}>← Voltar</button>
	<h1>Análise do lote</h1>

	{#if revenda}
		<section class="cartao" class:foco={bloco === 'margem'}>
			<div class="cab">{@render perg('margem', 'até quanto dar de lance')}</div>
			<RevendaFaixas {revenda} equipe={conta.eu.equipe} />
		</section>
	{/if}

	{#if margem}
		<section class="cartao" aria-label="Margem de revenda" class:foco={bloco === 'margem'}>
			<div class="cab">
				<h2>Até quanto dar de lance</h2>
				{@render perg('margem', 'até quanto dar de lance')}
			</div>
			<div class="faixa ok">
				<p class="rot">Vendendo rápido</p>
				<p class="valor numero">lance até {reaisComCentavos(margem.corte_rapido)}</p>
				<p class="s numero">para revender por {reaisComCentavos(margem.venda_rapida)}</p>
			</div>
			<div class="faixa aviso">
				<p class="rot">Sem pressa</p>
				<p class="valor numero">lance até {reaisComCentavos(margem.corte_sem_pressa)}</p>
				<p class="s numero">para revender por {reaisComCentavos(margem.sem_pressa)}</p>
			</div>
			<p class="nota">
				O lance máximo já desconta a comissão do leiloeiro e a taxa do edital. Frete, documento e
				conserto não entram na conta.
			</p>
			<p class="nota">
				{margem.anuncios > 0
					? `Preço de revenda de ${margem.anuncios} anúncios`
					: 'Preço de revenda estimado pela IA'}
				· {quando(margem.coletado_em)}
			</p>
		</section>
	{/if}

	{#if p}
		<section class="cartao" aria-label="Parecer da IA" class:foco={bloco === 'parecer'}>
			<div class="cab">
				<h2>Parecer sobre o lote</h2>
				{@render perg('parecer', 'parecer sobre o lote')}
			</div>
			{#if p.veredito}<Etiqueta tom={tomVeredito(p.veredito)} ponto>
					{p.veredito}{p.nota != null ? ` · nota ${p.nota.toLocaleString('pt-BR')}` : ''}
				</Etiqueta>{/if}
			{#if p.resumo}<p>{p.resumo}</p>{/if}
			{#if p.nota_descontos.length}<p class="s">
					<b>O que tirou da nota:</b>
					{p.nota_descontos.join(' · ')}
				</p>{/if}
			{#if p.historico}<p class="s"><b>Histórico:</b> {p.historico}</p>{/if}
			{#if p.ate_onde_ir}<p class="s"><b>Até onde ir:</b> {p.ate_onde_ir}</p>{/if}
			{#if p.fonte_ia}<p class="nota">Feita por {p.fonte_ia}</p>{/if}
		</section>

		{#if p.fatos.length}
			<section
				class="cartao"
				aria-label="Origem, documento e edital"
				class:foco={bloco === 'origem'}
			>
				<div class="cab">
					<h2>Origem, documento e edital</h2>
					{@render perg('origem', 'origem, documento e edital')}
				</div>
				<ul class="lista">
					{#each p.fatos as f, i (i)}
						<li>
							<b>{f.grupo}</b> <span>{f.texto}</span>
							{#if f.base || f.certeza}<span class="s">
									{[f.certeza, f.base].filter(Boolean).join(' · ')}
								</span>{/if}
						</li>
					{/each}
				</ul>
			</section>
		{/if}

		{#if p.mercado && (p.mercado.revende || p.mercado.lacunas || p.mercado.seguro)}
			<section class="cartao" aria-label="Mercado de revenda" class:foco={bloco === 'mercado'}>
				<div class="cab">
					<h2>Mercado de revenda</h2>
					{@render perg('mercado', 'mercado de revenda')}
				</div>
				<ul class="lista">
					{#if p.mercado.revende}<li><b>Revende</b> <span>{p.mercado.revende}</span></li>{/if}
					{#if p.mercado.tendencia_preco}<li>
							<b>Preço de usado</b> <span>{p.mercado.tendencia_preco}</span>
						</li>{/if}
					{#if p.mercado.seguro}<li><b>Seguro</b> <span>{p.mercado.seguro}</span></li>{/if}
					{#if p.mercado.lacunas}<li><b>Faltou</b> <span>{p.mercado.lacunas}</span></li>{/if}
				</ul>
				{#if p.mercado.onde_procurou}<p class="nota">
						Procurou em {p.mercado.onde_procurou}{p.mercado.data_pesquisa
							? ` · ${p.mercado.data_pesquisa}`
							: ''}
					</p>{/if}
			</section>
		{/if}

		{#if p.pontos_fortes.length}
			<section class="cartao" aria-label="Pontos fortes" class:foco={bloco === 'fortes'}>
				<div class="cab">
					<h2>Pontos fortes</h2>
					{@render perg('fortes', 'pontos fortes')}
				</div>
				<ul class="lista">
					{#each p.pontos_fortes as r, i (i)}<li>{r.titulo}</li>{/each}
				</ul>
			</section>
		{/if}

		{#if p.pecas.length || p.custo_reparo_estimado}
			<section class="cartao" aria-label="Peças e conserto" class:foco={bloco === 'pecas'}>
				<div class="cab">
					<h2>Peças e conserto (preço no Mercado Livre)</h2>
					{@render perg('pecas', 'peças e conserto (preço no mercado livre)')}
				</div>
				<ul class="lista">
					{#each p.pecas as x, i (i)}
						<li class:fraco={!x.confirmado || x.preco_min == null}>
							<span>{x.peca}</span>
							<b class="numero">
								{x.preco_min != null
									? real(x.preco_min) +
										(x.preco_max != null && x.preco_max !== x.preco_min
											? ' a ' + real(x.preco_max)
											: '')
									: 'sem preço confirmado'}
							</b>
							{#if !x.confirmado}<span class="s">só suspeita: conferir na visita</span>{/if}
							{#if x.obs}<span class="s">{x.obs}</span>{/if}
							{#if seguro(x.link)}<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- anúncio externo -->
								<a href={seguro(x.link)} target="_blank" rel="noopener noreferrer">
									ver anúncio ({host(x.link ?? '')}) ↗
								</a>{/if}
						</li>
					{/each}
				</ul>
				{#if p.custo_reparo_estimado}
					<p><b>Conserto, somando tudo:</b> {p.custo_reparo_estimado}</p>
					<p class="nota">Não entra na conta do lance.</p>
				{/if}
			</section>
		{/if}

		{#if p.riscos.length || p.problemas_do_modelo.length}
			<section class="cartao" aria-label="Riscos" class:foco={bloco === 'riscos'}>
				<div class="cab">
					<h2>Riscos e problemas conhecidos</h2>
					{@render perg('riscos', 'riscos e problemas conhecidos')}
				</div>
				<ul class="lista">
					{#each [...p.riscos, ...p.problemas_do_modelo] as r, i (i)}
						<li>
							<b>{r.titulo}</b>
							{#if r.explicacao}<span class="s">{r.explicacao}</span>{/if}
							{#if r.custo}<span class="s">Custo: {r.custo}</span>{/if}
							{#if seguro(r.fonte)}<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- fonte externa -->
								<a href={seguro(r.fonte)} target="_blank" rel="noopener noreferrer">
									fonte: {host(r.fonte ?? '')} ↗
								</a>{/if}
						</li>
					{/each}
				</ul>
			</section>
		{/if}

		{#if p.fotos_vistas.length || p.nao_deu_para_ver.length}
			<section class="cartao" aria-label="Fotos" class:foco={bloco === 'fotos'}>
				<div class="cab">
					<h2>O que a IA viu nas fotos</h2>
					{@render perg('fotos', 'o que a ia viu nas fotos')}
				</div>
				<ul class="lista">
					{#each p.fotos_vistas as f, i (i)}<li>
							<b>Foto {f.foto}</b> <span class="s">{f.o_que_vi}</span>
						</li>{/each}
				</ul>
				{#if p.nao_deu_para_ver.length}<p class="s">
						<b>Não deu para ver:</b>
						{p.nao_deu_para_ver.join(' · ')}
					</p>{/if}
			</section>
		{/if}

		{#if p.na_visita.length}
			<section class="cartao" aria-label="Na visita" class:foco={bloco === 'visita'}>
				<div class="cab">
					<h2>Na visita ao pátio, confira</h2>
					{@render perg('visita', 'na visita ao pátio, confira')}
				</div>
				<ul class="lista">
					{#each p.na_visita as v, i (i)}<li>{v}</li>{/each}
				</ul>
			</section>
		{/if}

		{#if p.fontes.length}
			<section class="cartao" aria-label="Fontes" class:foco={bloco === 'fontes'}>
				<div class="cab">
					<h2>Fontes que a IA consultou</h2>
					{@render perg('fontes', 'fontes que a ia consultou')}
				</div>
				<p class="fontes">
					{#each p.fontes.slice(0, 12) as u, i (i)}<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- fonte externa -->
						<a href={u} target="_blank" rel="noopener noreferrer">{host(u)}</a>{/each}
				</p>
			</section>
		{/if}
	{:else}
		<section class="cartao" aria-label="O que a IA achou">
			<h2>Parecer sobre o lote</h2>
			<ul class="achados">
				{#each data.relatorio.achados as achado, i (i)}
					<li>
						<Etiqueta tom={TOM_DO_ACHADO[achado.tipo] ?? 'neutro'} ponto>{achado.titulo}</Etiqueta>
						{#if achado.detalhe}<p class="s">{achado.detalhe}</p>{/if}
					</li>
				{:else}
					<li class="s">Nada a apontar.</li>
				{/each}
			</ul>
			<p class="nota">Conserto e peças são só apoio: confira pessoalmente antes de dar lance.</p>
		</section>
	{/if}
</div>

{#if bloco}
	<ConversaDoLote
		loteId={data.relatorio.lote_id}
		{bloco}
		equipe={conta.eu.equipe}
		aoFechar={() => (bloco = null)}
	/>
{/if}

<style>
	.cab {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
	}
	.cab:only-child,
	.cartao > .cab:first-child:not(:has(h2)) {
		justify-content: flex-end;
		margin-bottom: -6px;
	}
	.perg {
		flex: none;
		border: 0;
		background: var(--marca-s);
		color: var(--marca-t);
		font: inherit;
		font-weight: 800;
		font-size: 12px;
		border-radius: 999px;
		padding: 6px 11px;
		cursor: pointer;
		white-space: nowrap;
	}
	.perg.on {
		background: var(--marca);
		color: #fff;
	}
	.cartao.foco {
		box-shadow: 0 0 0 2px var(--marca);
	}
	@media (min-width: 1024px) {
		.tela.com-conversa {
			padding-right: 416px;
		}
	}
	.tela {
		padding: calc(16px + env(safe-area-inset-top)) 16px 16px;
		display: flex;
		flex-direction: column;
		gap: 12px;
	}
	.voltar {
		align-self: flex-start;
		border: 0;
		background: none;
		color: var(--marca-t);
		font-weight: 700;
		font-size: 14px;
		cursor: pointer;
	}
	h1 {
		font-size: 24px;
		font-weight: 800;
		letter-spacing: -0.4px;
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
		gap: 10px;
		box-shadow: 0 0 0 1px var(--ln);
	}
	.faixa {
		border-radius: var(--raio-s);
		padding: 10px 12px;
	}
	.faixa.ok {
		background: var(--ok-s);
		color: var(--ok-t);
	}
	.faixa.aviso {
		background: var(--av-s);
		color: var(--av-t);
	}
	.rot {
		font-size: 11px;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
	}
	.valor {
		font-size: 20px;
		font-weight: 800;
		letter-spacing: -0.3px;
	}
	.s {
		font-size: 12.5px;
		color: var(--tx2);
	}
	.faixa .s {
		color: inherit;
		opacity: 0.85;
	}
	.nota {
		font-size: 12.5px;
		color: var(--tx2);
	}
	.lista {
		list-style: none;
		display: flex;
		flex-direction: column;
		gap: 10px;
	}
	.lista li {
		display: flex;
		flex-direction: column;
		gap: 2px;
	}
	.lista li.fraco {
		opacity: 0.75;
	}
	.lista a,
	.fontes a {
		color: var(--marca-t);
		font-size: 13px;
		font-weight: 700;
	}
	.fontes {
		display: flex;
		flex-wrap: wrap;
		gap: 6px 12px;
	}
	.achados {
		list-style: none;
		display: flex;
		flex-direction: column;
		gap: 10px;
	}
	.achados li {
		display: flex;
		flex-direction: column;
		gap: 4px;
		align-items: flex-start;
	}
	@media (min-width: 900px) {
		.tela {
			max-width: 1200px;
			margin: 0 auto;
			padding: 36px;
			display: grid;
			grid-template-columns: repeat(2, minmax(0, 1fr));
			align-content: start;
			align-items: start;
			gap: 20px;
		}
		.voltar,
		h1 {
			grid-column: 1 / -1;
		}
		h1 {
			font-size: 32px;
		}
		.cartao {
			padding: 22px 24px;
		}
	}
</style>
