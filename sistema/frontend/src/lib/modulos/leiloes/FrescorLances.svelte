<script lang="ts">
	// "Lances do site às 14:02 · ↻ Atualizar" (protótipo design/prototipo-atualizar-lances.html).
	// Uma linha discreta acima da lista. Atualiza sozinha a cada 3 min com a tela à vista; o servidor
	// lê o site no máximo a cada 30 s por leilão, não importa quantas pessoas toquem.
	import { FalhaDaApi } from '#lib/api/cliente.ts';
	import { atualizarLances } from './leiloes.ts';

	let {
		leilaoId,
		lancesEm,
		pode,
		leiloeiro = '',
		automatico = true,
		aoAtualizar
	}: {
		leilaoId: number;
		lancesEm: string | null | undefined;
		/** a Sodré bloqueia leitura por robô: lá não dá para atualizar. */
		pode: boolean;
		/** o aviso de "bloqueia leitura" é só da Sodré (antes aparecia em todo leilão sem link). */
		leiloeiro?: string;
		/** só um lugar da tela atualiza sozinho (a lista); a ficha só tem o botão. */
		automatico?: boolean;
		/** lotes cujo lance subiu; a página recarrega a lista. */
		aoAtualizar: (novos: number[]) => Promise<void> | void;
	} = $props();

	const AUTOMATICO = 3 * 60 * 1000;
	let atualizando = $state(false);
	let erro = $state('');
	let resultado = $state<{ novos: number; em: string } | null>(null);
	// o horário da última leitura vale até a agenda recarregar com ele
	const em = $derived(resultado?.em ?? lancesEm);

	const hora = (iso: string) =>
		new Date(iso).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });

	async function atualizar() {
		if (atualizando || !pode) return;
		atualizando = true;
		erro = '';
		try {
			const r = await atualizarLances(leilaoId);
			await aoAtualizar(r.novos);
			if (r.lances_em) resultado = { novos: r.leu ? r.novos.length : 0, em: r.lances_em };
		} catch (e) {
			erro = e instanceof FalhaDaApi ? e.message : 'O site não respondeu.';
		} finally {
			atualizando = false;
		}
	}

	// sozinho a cada 3 min, só com a tela à vista (aba escondida não gasta)
	$effect(() => {
		if (!pode || !automatico) return;
		const id = setInterval(() => {
			if (document.visibilityState === 'visible') void atualizar();
		}, AUTOMATICO);
		return () => clearInterval(id);
	});
</script>

{#if !pode}
	<p class="frescor"><span>Lances de quando o leilão foi importado</span></p>
	{#if /sodr/i.test(leiloeiro)}<p class="aviso" role="note">
			A Sodré bloqueia leitura automática, então a lista não atualiza sozinha. O lance do lote que
			está passando aparece no placar ao vivo.
		</p>{/if}
{:else}
	<div class="frescor">
		<span role="status">
			{#if erro}
				<span class="erro">{erro}</span>
			{:else if resultado}
				{#if resultado.novos > 0}<b class="novos">
						{resultado.novos}
						{resultado.novos === 1 ? 'lance novo' : 'lances novos'}
					</b>{:else}Nenhum lance novo{/if} · às {hora(resultado.em)}
			{:else if em}
				Lances do site às {hora(em)}
			{:else}
				Lances de quando o leilão foi importado
			{/if}
		</span>
		<button type="button" onclick={atualizar} disabled={atualizando}>
			{#if atualizando}<span class="gira" aria-hidden="true"></span> Atualizando…{:else}↻ {erro
					? 'Tentar de novo'
					: 'Atualizar'}{/if}
		</button>
	</div>
{/if}

<style>
	.frescor {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
		font-size: 12px;
		color: var(--tx3);
		padding: 0 4px;
		min-height: 30px;
	}
	button {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		flex: none;
		border: 0;
		background: none;
		color: var(--marca);
		font: inherit;
		font-weight: 800;
		font-size: 12.5px;
		cursor: pointer;
		padding: 6px 8px;
		border-radius: 999px;
	}
	button:hover:not(:disabled) {
		background: var(--marca-s);
	}
	button:disabled {
		color: var(--tx3);
		cursor: default;
	}
	.gira {
		display: inline-block;
		width: 12px;
		height: 12px;
		border: 2px solid currentColor;
		border-right-color: transparent;
		border-radius: 50%;
		animation: gira 0.8s linear infinite;
	}
	@keyframes gira {
		to {
			transform: rotate(360deg);
		}
	}
	.novos {
		color: var(--ok-t);
	}
	.erro {
		color: var(--rv-t);
	}
	.aviso {
		background: var(--av-s);
		color: var(--av-t);
		border-radius: 12px;
		padding: 10px 12px;
		font-size: 12.5px;
		line-height: 1.45;
		margin: 0 0 8px;
	}
</style>
