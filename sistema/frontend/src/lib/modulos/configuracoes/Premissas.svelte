<script lang="ts">
	// Só a equipe: os números que montam as faixas de revenda (protótipo aprovado em 06/12).
	// Mudou aqui, muda a conta de todos os relatórios na próxima vez que abrirem.
	import { api, pegar, FalhaDaApi, type Esquema } from '#lib/api/cliente.ts';
	import Botao from '#lib/ui/Botao.svelte';

	type Premissas = Esquema<'Premissas'>;
	type Campo = Exclude<keyof Premissas, 'cidade'>;

	let p = $state<Premissas | null>(null);
	let salvando = $state(false);
	let msg = $state('');
	let erro = $state('');

	async function carregar() {
		try {
			p = await pegar(api.GET('/api/configuracoes/revenda'));
		} catch (e) {
			erro = e instanceof FalhaDaApi ? e.message : 'Não consegui abrir as premissas.';
		}
	}
	void carregar();

	async function salvar(evento: SubmitEvent) {
		evento.preventDefault();
		if (!p) return;
		erro = '';
		msg = '';
		salvando = true;
		try {
			p = await pegar(api.PUT('/api/configuracoes/revenda', { body: p }));
			msg = 'Salvo. Os relatórios já mostram as faixas com estes números.';
		} catch (e) {
			erro = e instanceof FalhaDaApi ? e.message : 'Não deu para salvar agora.';
		} finally {
			salvando = false;
		}
	}

	const DESCONTOS: { campo: Campo; nome: string; obs?: string }[] = [
		{ campo: 'desconto_limpo', nome: 'Carro limpo' },
		{ campo: 'desconto_mecanico', nome: 'Defeito mecânico/elétrico' },
		{ campo: 'desconto_sinistro', nome: 'Sinistro recuperado ou blindado' },
		{ campo: 'desconto_grave', nome: 'Defeito grave ou estrutural' },
		{
			campo: 'chineses_alta',
			nome: 'Concorrência dos chineses: alta',
			obs: 'a mais no desconto, quando há carro chinês novo na mesma faixa'
		},
		{
			campo: 'chineses_media',
			nome: 'Concorrência dos chineses: média',
			obs: 'a mais no desconto'
		},
		{ campo: 'preco_caindo', nome: 'Preço de usado já caindo', obs: 'a mais no desconto' }
	];
	const FAIXAS: { campo: Campo; nome: string; obs: string; ponto: string }[] = [
		{ campo: 'neg_otima', nome: 'Ótima', obs: 'anúncios mais caros · 45–60 dias', ponto: 'p-ot' },
		{ campo: 'neg_boa', nome: 'Boa', obs: 'preço do meio · ~30 dias', ponto: 'p-bo' },
		{
			campo: 'neg_apertada',
			nome: 'Apertada',
			obs: 'anúncios mais baratos · ~15 dias',
			ponto: 'p-ap'
		},
		{
			campo: 'neg_limite',
			nome: 'No limite',
			obs: 'repasse para lojista · 1–3 dias',
			ponto: 'p-li'
		}
	];
</script>

{#if p}
	<form class="prem" onsubmit={salvar}>
		<div class="cartao">
			<h3>Quanto carro de leilão vale menos</h3>
			<p class="s">Usado só quando não há anúncios de leilão suficientes do modelo.</p>
			{#each DESCONTOS as d (d.campo)}
				<label class="campo">
					<span>
						{d.nome}{#if d.obs}<small>{d.obs}</small>{/if}
					</span>
					<span class="num">
						<input type="number" min="0" max="90" step="0.5" bind:value={p[d.campo]} />%
					</span>
				</label>
			{/each}
			<label class="campo">
				<span>Anúncios de leilão mínimos<small>para usar o preço deles direto</small></span>
				<span class="num">
					<input type="number" min="1" max="50" step="1" bind:value={p.min_anuncios_leilao} />
				</span>
			</label>
		</div>

		<div class="cartao">
			<h3>As 4 faixas</h3>
			<p class="s">Negociação = quanto sai abaixo do anúncio.</p>
			{#each FAIXAS as f (f.campo)}
				<label class="campo">
					<span>
						<span class="nome"><span class="ponto {f.ponto}"></span>{f.nome}</span><small>
							{f.obs}
						</small>
					</span>
					<span class="num">
						−<input type="number" min="0" max="90" step="0.5" bind:value={p[f.campo]} />%
					</span>
				</label>
			{/each}
		</div>

		<div class="cartao">
			<h3>Faixas de lance (ao vivo)</h3>
			<p class="s">Ótimo, bom, apertado e ultrapassou: cada faixa garante este lucro.</p>
			<label class="campo">
				<span>Lucro mínimo<small>em % do preço de revenda</small></span>
				<span class="num">
					<input type="number" min="0" max="90" step="0.5" bind:value={p.lucro_minimo} />%
				</span>
			</label>
		</div>

		<div class="cartao">
			<h3>Onde procurar</h3>
			<label class="campo">
				<span>Cidade do comprador</span>
				<span class="num">
					<input class="txt" type="text" maxlength="60" bind:value={p.cidade} />
				</span>
			</label>
			<label class="campo">
				<span>Mínimo de anúncios<small>abaixo disso, a IA amplia a região</small></span>
				<span class="num">
					<input type="number" min="1" max="50" step="1" bind:value={p.min_anuncios} />
				</span>
			</label>
		</div>

		{#if erro}<p class="erro" role="alert">{erro}</p>{/if}
		{#if msg}<p class="ok-msg" role="status">{msg}</p>{/if}
		<Botao type="submit" largo ocupado={salvando}>Salvar premissas</Botao>
	</form>
{:else if erro}
	<p class="erro" role="alert">{erro}</p>
{:else}
	<p class="s">Carregando…</p>
{/if}

<style>
	.prem {
		display: flex;
		flex-direction: column;
		gap: 12px;
	}
	.cartao {
		background: var(--sup);
		border-radius: var(--raio-m);
		box-shadow: 0 0 0 1px var(--ln);
		padding: 14px;
	}
	h3 {
		font-size: 15px;
		margin-bottom: 2px;
	}
	.s {
		font-size: 12.5px;
		color: var(--tx2);
		margin-bottom: 4px;
	}
	.campo {
		display: grid;
		grid-template-columns: 1fr auto;
		align-items: center;
		gap: 8px;
		padding: 9px 0;
		border-top: 1px solid var(--ln);
		font-size: 13.5px;
	}
	.campo:first-of-type {
		border-top: 0;
	}
	small {
		display: block;
		color: var(--tx2);
		font-size: 11.5px;
	}
	.num {
		display: flex;
		align-items: center;
		gap: 4px;
		font-weight: 700;
		color: var(--tx2);
	}
	input {
		width: 76px;
		height: 38px;
		border-radius: 12px;
		border: 0;
		box-shadow: 0 0 0 1px var(--ln2);
		background: var(--sup2);
		color: var(--tx);
		text-align: right;
		padding: 0 10px;
		font: inherit;
		font-weight: 700;
	}
	input.txt {
		width: 110px;
		text-align: left;
	}
	input:focus {
		outline: none;
		box-shadow: 0 0 0 2px var(--marca);
	}
	.nome {
		display: inline-flex;
		align-items: center;
		gap: 8px;
		font-weight: 700;
	}
	.ponto {
		width: 10px;
		height: 10px;
		border-radius: 50%;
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
	.erro {
		background: var(--rv-s);
		color: var(--rv-t);
		padding: 10px 12px;
		border-radius: 12px;
		font-size: 14px;
	}
	.ok-msg {
		background: var(--ok-s);
		color: var(--ok-t);
		padding: 10px 12px;
		border-radius: 12px;
		font-size: 14px;
	}
</style>
