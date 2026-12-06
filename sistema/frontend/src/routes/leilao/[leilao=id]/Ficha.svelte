<script lang="ts">
	// Detalhe do lote (protótipo v6): fotos, estrela e as abas Resumo, Relatório, Fotos, Conta e Edital.
	// No celular é uma folha que sobe por cima (o vídeo segue tocando); no computador ocupa a coluna da
	// lista, com "‹ Voltar aos lotes".
	import type { Snippet } from 'svelte';
	import { resolve } from '$app/paths';
	import { fotos, pedirAnalise, type LoteNaAgenda } from '#modulos/leiloes';
	import { porcento, reais } from '#lib/nucleo/dinheiro.ts';
	import type { DadosDoPlacar } from '#modulos/ao-vivo';
	import {
		ComparativoOlx,
		SeComprar,
		RevendaAoVivo,
		RevendaFaixas,
		type RelatorioCompleto
	} from '#modulos/relatorios';
	import { PrecoMercado } from '#modulos/precos';
	import type { Tom } from '#lib/ui/tom.ts';
	import Etiqueta from '#lib/ui/Etiqueta.svelte';
	import Segmento from '#lib/ui/Segmento.svelte';

	let {
		lote,
		quando,
		edital,
		site,
		favorito,
		podeFavoritar,
		equipe,
		aberta,
		aoFavoritar,
		aoFechar,
		aoMudarFotos,
		status,
		frescor,
		placar = null,
		relatorio = null
	}: {
		lote: LoteNaAgenda;
		quando: string;
		edital: string;
		site: string;
		favorito: boolean;
		podeFavoritar: boolean;
		equipe: boolean;
		aberta: boolean;
		aoFavoritar: () => void;
		aoFechar: () => void;
		aoMudarFotos: () => void;
		status: Snippet;
		/** "Lances do site às 14:02 · ↻ Atualizar": vale para todas as abas da ficha. */
		frescor?: Snippet;
		/** O placar, quando este lote é o que está passando (a aba Conta usa o lance de agora). */
		placar?: DadosDoPlacar | null;
		relatorio?: RelatorioCompleto | null;
	} = $props();
	const TOM: Record<string, Tom> = { bom: 'ok', aviso: 'aviso', ruim: 'ruim' };

	// Aba Conta: o comparativo da OLX e as faixas de lance (sem IA), com o lance de agora.
	const revenda = new RevendaAoVivo();
	$effect(() => revenda.seguir(lote.id, placar?.lance ?? lote.lance_inicial));

	type Aba = 'resumo' | 'fotos' | 'relatorio' | 'conta' | 'edital';
	let aba = $state<Aba>('resumo');
	let atual = $state(0);
	let rolo = $state<HTMLDivElement>();
	$effect(() => {
		void lote.id; // trocou de lote: volta para a 1ª foto e o resumo
		atual = 0;
		aba = 'resumo';
		rolo?.scrollTo({ left: 0 });
	});
	function rolou() {
		if (rolo) atual = Math.round(rolo.scrollLeft / rolo.clientWidth);
	}
	function verFoto(i: number) {
		aba = 'resumo';
		rolo?.scrollTo({ left: i * rolo.clientWidth, behavior: 'smooth' });
	}

	// ---- análise grátis (sem IA) ----
	let analisando = $state(false),
		copiado = $state(false);
	const naFila = $derived(analisando || lote.analise_estado === 'na_fila');
	async function analisar() {
		analisando = true;
		try {
			await pedirAnalise(lote.id);
			// a análise leva uns segundos (consulta a FIPE): recarrega até ficar pronta
			for (let i = 0; i < 20; i++) {
				await new Promise((r) => setTimeout(r, 2000));
				aoMudarFotos();
				if (lote.analise_estado === 'pronta' || lote.analise_estado === 'erro') break;
			}
		} finally {
			analisando = false;
		}
	}
	async function copiar() {
		await navigator.clipboard.writeText(lote.codigo_fipe);
		copiado = true;
		setTimeout(() => (copiado = false), 2000);
	}

	let enviando = $state(false),
		erro = $state('');
	async function enviar(e: Event) {
		const input = e.currentTarget as HTMLInputElement;
		if (!input.files?.length) return;
		enviando = true;
		erro = '';
		try {
			await fotos.enviar(lote.id, input.files);
			aoMudarFotos();
		} catch (x) {
			erro = x instanceof Error ? x.message : 'Não consegui enviar.';
		} finally {
			enviando = false;
			input.value = '';
		}
	}
	async function apagar(id: number) {
		await fotos.apagar(id);
		aoMudarFotos();
	}
</script>

{#if aberta}<button type="button" class="veu" aria-label="Fechar detalhe" onclick={aoFechar}
	></button>{/if}
<aside class="ficha" class:aberta aria-label="Detalhe do lote {lote.numero}">
	<button type="button" class="voltar" onclick={aoFechar}>‹ Voltar aos lotes</button>
	<div class="heroi">
		{#if lote.fotos.length}
			<div class="rolo" bind:this={rolo} onscroll={rolou}>
				{#each lote.fotos as src, i (src)}
					<img {src} alt="Foto {i + 1} do lote {lote.numero}" loading={i ? 'lazy' : 'eager'} />
				{/each}
			</div>
			<span class="contador numero">{atual + 1}/{lote.fotos.length}</span>
		{:else}
			<div class="sem-foto">Sem fotos</div>
		{/if}
		<div class="heroi-topo">
			<button type="button" class="vidro fechar" aria-label="Fechar detalhe" onclick={aoFechar}>
				✕
			</button>
			<button
				type="button"
				class="vidro"
				class:on={favorito}
				aria-pressed={favorito}
				aria-label="Favorito"
				disabled={!podeFavoritar}
				title={podeFavoritar ? 'Favorito' : 'Entre na sua conta para favoritar'}
				onclick={aoFavoritar}
			>
				★
			</button>
		</div>
	</div>

	<div class="folha">
		<p class="rot">Lote {lote.numero}{quando ? ` · ${quando}` : ''}</p>
		<h2>{lote.titulo}</h2>
		<div class="etis">
			<Etiqueta>{lote.tipo === 'moto' ? 'Moto' : 'Carro'}</Etiqueta>
			{#if lote.ano}<Etiqueta>{lote.ano}</Etiqueta>{/if}
		</div>
		{#if frescor}<div class="frescor-ficha">{@render frescor()}</div>{/if}

		<Segmento
			rotulo="Partes da ficha"
			valor={aba}
			aoEscolher={(v: Aba) => (aba = v)}
			opcoes={[
				{ valor: 'resumo', nome: 'Resumo' },
				{ valor: 'relatorio', nome: 'Relatório' },
				{ valor: 'fotos', nome: 'Fotos' },
				{ valor: 'conta', nome: 'Conta' },
				{ valor: 'edital', nome: 'Edital' }
			]}
		/>

		{#if aba === 'resumo'}
			<div class="grade2">
				<div class="tile">
					<span class="rot">
						FIPE{lote.fipe_mes ? ` · ${lote.fipe_mes.replace(' de ', '/')}` : ''}
					</span>
					<b class="numero">{lote.fipe ? reais(lote.fipe) : '—'}</b>
					{#if lote.modelo_fipe}<small>{lote.modelo_fipe}</small>{:else if !lote.fipe}<small>
							não informada
						</small>{/if}
				</div>
				<div class="tile">
					<span class="rot">{lote.ja_tem_lance ? 'Lance atual no site' : 'Lance inicial'}</span>
					<b class="numero">{lote.lance_inicial ? reais(lote.lance_inicial) : '—'}</b>
					{#if lote.pagaria_inicial != null}
						<small class="numero">pagaria {reais(lote.pagaria_inicial)}</small>
					{/if}
				</div>
				{#if lote.lance_maximo}
					<div class="tile ok">
						<span class="rot">Ótimo até</span>
						<b class="numero">{reais(lote.lance_otimo)}</b>
						<small>bom até {reais(lote.lance_bom)}</small>
					</div>
					<div class="tile">
						<span class="rot">Máximo</span>
						<b class="numero">{reais(lote.lance_maximo)}</b>
						<small>de lance (já sem comissão e taxa)</small>
					</div>
				{/if}
			</div>
			{#if !lote.lance_maximo}<p class="s">
					Sem análise do painel para este lote{lote.fipe ? '' : ' (FIPE não achada)'}.
				</p>{/if}
			{#if lote.analise_aviso}<p class="aviso-fipe" role="note">⚠ {lote.analise_aviso}</p>{/if}
			{#if lote.codigo_fipe}
				<div class="conferir">
					<span>Código FIPE <b class="numero">{lote.codigo_fipe}</b></span>
					<button type="button" class="lk" onclick={copiar}>
						{copiado ? 'Copiado ✓' : 'Copiar'}
					</button>
					<a
						class="lk"
						href="https://veiculos.fipe.org.br/"
						target="_blank"
						rel="noopener noreferrer"
					>
						Conferir na FIPE ↗
					</a>
				</div>
				<p class="s">No site da FIPE, use “Pesquisa por código Fipe” e cole o código.</p>
			{/if}
			<PrecoMercado loteId={lote.id} {equipe} />
			{#if lote.descricao}<p class="desc">{lote.descricao}</p>{/if}
			<div class="botoes-analise">
				<button type="button" class="bt-analise" disabled={naFila} onclick={analisar}>
					{naFila
						? 'Analisando…'
						: lote.analise_estado === 'pronta'
							? 'Recalcular estimativa FIPE'
							: 'Calcular estimativa FIPE'}
				</button>
				<small class="s">Estimativa gratuita pela tabela FIPE e pelas regras do leilão.</small>
				<h3>Relatório do lote</h3>
				{@render status()}
			</div>
		{:else if aba === 'fotos'}
			{#if lote.fotos.length}
				<div class="grade-fotos">
					{#each lote.fotos as src, i (src)}
						<div class="mini">
							<button type="button" onclick={() => verFoto(i)} aria-label="Ver foto {i + 1}">
								<img {src} alt="" loading="lazy" />
							</button>
							{#if equipe}
								<button
									type="button"
									class="apagar"
									aria-label="Apagar foto {i + 1}"
									onclick={() => apagar(lote.foto_ids[i])}
								>
									×
								</button>
							{/if}
						</div>
					{/each}
				</div>
			{:else}
				<p class="s">Este lote ainda não tem fotos.</p>
			{/if}
			{#if equipe}
				<label class="enviar" class:ocupado={enviando}>
					{enviando ? 'Enviando…' : '+ Adicionar fotos'}
					<input
						type="file"
						accept="image/jpeg,image/png,image/webp"
						multiple
						disabled={enviando}
						onchange={enviar}
					/>
				</label>
				{#if erro}<p class="erro" role="alert">{erro}</p>{/if}
			{/if}
		{:else if aba === 'relatorio'}
			{@render status()}
			{#if relatorio}
				{#if relatorio.revenda}
					<div class="cartao-revenda"><RevendaFaixas revenda={relatorio.revenda} {equipe} /></div>
				{/if}
				<div class="achados">
					{#each relatorio.achados as a, i (i)}
						<div>
							<Etiqueta tom={TOM[a.tipo] ?? 'neutro'} ponto>{a.titulo}</Etiqueta>{#if a.detalhe}<p
									class="s"
								>
									{a.detalhe}
								</p>{/if}
						</div>
					{/each}
				</div>
				<a class="lk" href={resolve('/relatorio/[lote=id]', { lote: lote.id })}>
					Ver relatório completo →
				</a>
			{/if}
		{:else if aba === 'conta'}
			{@const lance = placar?.lance ?? lote.lance_inicial}
			<!-- a tabela vale antes do leilão também: usa o lance do site; com o vídeo rodando, o de agora -->
			{#if revenda.dados}
				<div class="cartao-revenda"><SeComprar loteId={lote.id} revenda={revenda.dados} /></div>
			{/if}
			{#if !revenda.dados?.simulacao}<div class="conta">
					{#if placar?.pagaria != null}
						<p class="lin"><span>Lance agora</span><b class="numero">{reais(placar.lance)}</b></p>
						<p class="lin">
							<span>{porcento(placar.comissao_pct)} do leiloeiro</span><b class="numero">
								{reais(placar.comissao)}
							</b>
						</p>
						<p class="lin"><span>Taxa do lote</span><b class="numero">{reais(placar.taxa)}</b></p>
						<p class="lin total">
							<b>Você pagaria</b><b class="numero">{reais(placar.pagaria)}</b>
						</p>
					{:else if lance != null && lote.pagaria_inicial != null}
						<p class="lin">
							<span>{lote.ja_tem_lance ? 'Lance atual no site' : 'Lance inicial'}</span><b
								class="numero"
							>
								{reais(lance)}
							</b>
						</p>
						<p class="lin">
							<span>Comissão + taxa</span><b class="numero">
								{reais(lote.pagaria_inicial - lance)}
							</b>
						</p>
						<p class="lin total">
							<b>Você pagaria</b><b class="numero">{reais(lote.pagaria_inicial)}</b>
						</p>
					{:else}
						<p class="s">O site não mostra lance para este lote.</p>
					{/if}
				</div>{/if}
			{#if revenda.dados}
				<div class="cartao-revenda"><ComparativoOlx revenda={revenda.dados} {equipe} /></div>
			{:else if revenda.carregado}
				<p class="s sem-preco">
					Sem preço da OLX para este lote, então não dá para calcular o lucro. Peça a análise
					completa (ela pesquisa os anúncios){equipe ? ' ou busque o preço na aba Resumo' : ''}.
				</p>
			{/if}
		{:else}
			<p class="s">
				O edital diz a taxa de cada lote, o prazo para pagar e as regras de retirada. Leia antes de
				dar lance.
			</p>
			{#if site}
				<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -->
				<a class="lk" href={site} target="_blank" rel="noopener noreferrer">
					Ver no site do leiloeiro ↗
				</a>
			{/if}

			{#if edital}
				<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- edital no site do leiloeiro -->
				<a class="lk" href={edital} target="_blank" rel="noopener noreferrer">Abrir o edital ↗</a>
			{:else}
				<p class="s">O edital deste leilão ainda não foi cadastrado.</p>
			{/if}
		{/if}
	</div>
</aside>

<style>
	.frescor-ficha {
		margin: -4px -4px 2px;
	}
	.ficha {
		display: none;
	}
	.veu {
		position: fixed;
		inset: 0;
		z-index: 29;
		background: rgba(0, 0, 0, 0.45);
		border: 0;
	}
	.ficha.aberta {
		display: flex;
		flex-direction: column;
		position: fixed;
		left: 0;
		right: 0;
		bottom: 0;
		top: 12dvh;
		z-index: 30;
		overflow-y: auto;
		background: var(--sup);
		border-radius: var(--raio-g) var(--raio-g) 0 0;
		animation: sobe 0.25s ease;
	}
	@keyframes sobe {
		from {
			transform: translateY(100%);
		}
	}
	.voltar {
		display: none;
		background: none;
		border: 0;
		text-align: left;
		padding: 12px 16px 4px;
		font-weight: 800;
		color: var(--marca-t);
		cursor: pointer;
	}
	.cartao-revenda {
		background: var(--sup);
		border-radius: var(--raio-m);
		box-shadow: 0 0 0 1px var(--ln);
		padding: 14px;
	}
	.conta,
	.achados {
		display: flex;
		flex-direction: column;
		gap: 8px;
	}
	.lin {
		display: flex;
		justify-content: space-between;
		font-size: 14px;
	}
	.lin span {
		color: var(--tx2);
	}
	.lin.total {
		border-top: 1px solid var(--ln);
		padding-top: 8px;
		font-size: 16px;
	}
	.heroi {
		position: relative;
		background: var(--semfoto);
		flex: none;
	}
	.rolo {
		display: flex;
		overflow-x: auto;
		scroll-snap-type: x mandatory;
		scrollbar-width: none;
	}
	.rolo img {
		flex: 0 0 100%;
		width: 100%;
		aspect-ratio: 4 / 3;
		object-fit: cover;
		scroll-snap-align: start;
	}
	.sem-foto {
		height: 72px;
		display: grid;
		place-items: center;
		color: var(--semfoto-tx);
		font-weight: 700;
	}
	.heroi-topo {
		position: absolute;
		inset: calc(12px + env(safe-area-inset-top)) 12px auto;
		display: flex;
		justify-content: space-between;
	}
	.vidro {
		width: 40px;
		height: 40px;
		border-radius: 50%;
		border: 0;
		background: rgba(20, 18, 28, 0.55);
		backdrop-filter: blur(8px);
		color: #fff;
		font-size: 20px;
		cursor: pointer;
	}
	.vidro.on {
		color: var(--av);
	}
	.vidro:disabled {
		opacity: 0.6;
		cursor: default;
	}
	.fechar {
		font-size: 26px;
		line-height: 1;
	}
	.contador {
		position: absolute;
		right: 12px;
		bottom: 22px;
		background: rgba(20, 18, 28, 0.6);
		color: #fff;
		font-size: 12px;
		font-weight: 700;
		border-radius: var(--raio-pilula);
		padding: 3px 10px;
	}
	.folha {
		position: relative;
		margin-top: -14px;
		background: var(--sup);
		border-radius: var(--raio-g) var(--raio-g) 0 0;
		padding: 18px 16px 28px;
		display: flex;
		flex-direction: column;
		gap: 12px;
		flex: 1;
	}
	.rot {
		font-size: 11px;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--tx2);
	}
	h2 {
		font-size: 22px;
		font-weight: 800;
		letter-spacing: -0.4px;
		margin-top: -6px;
	}
	.etis {
		display: flex;
		gap: 6px;
		flex-wrap: wrap;
	}
	.grade2 {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 10px;
	}
	.tile {
		display: flex;
		flex-direction: column;
		gap: 3px;
		padding: 12px 14px;
		background: var(--sup-alta);
		border-radius: var(--raio-s);
		box-shadow: 0 0 0 1px var(--ln);
	}
	.tile b {
		font-size: 18px;
		font-weight: 800;
	}
	.tile small {
		font-size: 12px;
		color: var(--tx2);
	}
	.desc {
		font-size: 13.5px;
		color: var(--tx2);
		white-space: pre-line;
	}
	.s {
		font-size: 13px;
		color: var(--tx2);
	}
	.grade-fotos {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: 6px;
	}
	.mini {
		position: relative;
	}
	.mini > button:first-child {
		display: block;
		width: 100%;
		padding: 0;
		border: 0;
		background: none;
		cursor: pointer;
	}
	.mini img {
		width: 100%;
		aspect-ratio: 1;
		object-fit: cover;
		border-radius: 10px;
		display: block;
	}
	.apagar {
		position: absolute;
		top: 4px;
		right: 4px;
		width: 26px;
		height: 26px;
		border-radius: 50%;
		border: 0;
		background: rgba(20, 18, 28, 0.7);
		color: #fff;
		cursor: pointer;
	}
	.enviar {
		position: relative;
		text-align: center;
		font-weight: 700;
		color: var(--marca-t);
		background: var(--marca-s);
		border-radius: var(--raio-s);
		padding: 12px;
		cursor: pointer;
	}
	.enviar input {
		position: absolute;
		inset: 0;
		opacity: 0;
		cursor: pointer;
	}
	.enviar.ocupado {
		opacity: 0.6;
	}
	.aviso-fipe {
		background: var(--av-s);
		color: var(--av-t);
		border-radius: var(--raio-s);
		padding: 9px 12px;
		font-size: 13px;
		font-weight: 600;
	}
	.conferir {
		display: flex;
		align-items: center;
		gap: 12px;
		flex-wrap: wrap;
		font-size: 13.5px;
	}
	.conferir button.lk {
		background: none;
		border: 0;
		font: inherit;
		cursor: pointer;
	}
	.botoes-analise {
		display: flex;
		flex-direction: column;
		gap: 8px;
		border-top: 1px solid var(--ln);
		padding-top: 12px;
	}
	.bt-analise {
		align-self: flex-start;
		background: var(--marca-s);
		color: var(--marca-t);
		border: 0;
		border-radius: var(--raio-pilula);
		padding: 10px 16px;
		font-weight: 800;
		font-size: 14px;
		cursor: pointer;
		min-height: 42px;
	}
	.bt-analise:disabled {
		opacity: 0.6;
		cursor: default;
	}
	.erro {
		background: var(--rv-s);
		color: var(--rv-t);
		border-radius: var(--raio-s);
		padding: 10px 14px;
		font-weight: 600;
		font-size: 13.5px;
	}
	.lk {
		font-weight: 700;
		color: var(--marca-t);
	}
	@media (min-width: 1024px) {
		.veu {
			display: none;
		}
		.ficha,
		.ficha.aberta {
			position: static;
			top: auto;
			border-radius: var(--raio-m);
			box-shadow: 0 0 0 1px var(--ln);
			animation: entra 0.25s ease;
			max-height: calc(100dvh - 120px);
		}
		.voltar {
			display: block;
		}
		.fechar {
			visibility: hidden;
		}
	}
	@keyframes entra {
		from {
			transform: translateX(40px);
			opacity: 0;
		}
	}
</style>
