<script lang="ts">
	// A margem dentro do placar: onde o lance de agora cai (sobra rápido, só sem pressa, não sobra).
	import { reais } from '#lib/nucleo/dinheiro.ts';
	import Etiqueta from '#lib/ui/Etiqueta.svelte';
	import Faixa from '#lib/ui/Faixa.svelte';
	import { SITUACOES, situacao, type Cortes } from './situacao.ts';

	let {
		lance,
		cortes,
		doPainel = false
	}: {
		lance: number | null;
		cortes: Cortes;
		/** Cortes da análise sem IA do painel (ótimo / máximo) em vez da revenda do relatório. */
		doPainel?: boolean;
	} = $props();

	const PAINEL = {
		sobra_rapido: { tom: 'ok', texto: 'Ótimo' },
		so_sem_pressa: { tom: 'aviso', texto: 'Dentro do máximo' },
		nao_sobra: { tom: 'ruim', texto: 'Passou do máximo' }
	} as const;
	const agora = $derived(
		lance == null ? null : (doPainel ? PAINEL : SITUACOES)[situacao(lance, cortes)]
	);
</script>

<div class="margem">
	<!-- Sem este título, "rápido até R$ 14.428" logo abaixo de "Você pagaria R$ 14.290" parece
	     comparar o total pago. Os cortes são de LANCE (comissão e taxa já descontadas). -->
	<p class="titulo">Até quanto dar de lance</p>
	<Faixa
		valor={lance}
		limites={[cortes.rapido, cortes.sem_pressa]}
		rotulos={doPainel
			? [`ótimo até ${reais(cortes.rapido)}`, `máximo ${reais(cortes.sem_pressa)}`]
			: [`rápido até ${reais(cortes.rapido)}`, `sem pressa até ${reais(cortes.sem_pressa)}`]}
		descricao={agora ? `Lance atual: ${agora.texto}` : 'Ainda sem lance'}
	/>
	{#if agora}
		<div class="situacao"><Etiqueta tom={agora.tom} ponto>{agora.texto}</Etiqueta></div>
	{/if}
</div>

<style>
	.margem {
		margin-top: 14px;
	}
	.titulo {
		font-size: 11px;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--placar-mu);
	}
	.situacao {
		margin-top: 10px;
	}
</style>
