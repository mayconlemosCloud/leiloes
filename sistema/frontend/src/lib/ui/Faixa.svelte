<script lang="ts">
	// Faixa de 3 trechos (verde, amarelo, vermelho) com o marcador no valor atual.
	// Não sabe o que é margem: recebe os dois limites e os rótulos prontos.

	let {
		valor,
		limites,
		rotulos,
		descricao
	}: {
		valor: number | null;
		limites: [number, number];
		rotulos: [string, string];
		/** O que um leitor de tela fala (ex.: "Lance atual: sobra vendendo rápido"). */
		descricao: string;
	} = $props();

	const fim = $derived(Math.max(limites[1] * 1.2, (valor ?? 0) * 1.05, 1));
	const pct = (v: number) => `${Math.min(100, Math.max(0, (v / fim) * 100))}%`;
</script>

<div class="faixa" role="img" aria-label={descricao}>
	<span class="sg ok" style:width={pct(limites[0])}></span>
	<span class="sg av" style:width={pct(limites[1] - limites[0])}></span>
	<span class="sg rv"></span>
	{#if valor != null}<i style:left={pct(valor)}></i>{/if}
</div>
<div class="rotulos" aria-hidden="true">
	<span style:width={pct(limites[0])}>{rotulos[0]}</span>
	<span>{rotulos[1]}</span>
</div>

<style>
	.faixa {
		display: flex;
		position: relative;
		height: 8px;
		margin: 14px 0 6px;
	}
	.sg {
		height: 8px;
	}
	.ok {
		background: var(--ok);
		border-radius: 99px 0 0 99px;
	}
	.av {
		background: var(--av);
	}
	.rv {
		background: var(--rv);
		flex: 1;
		border-radius: 0 99px 99px 0;
	}
	i {
		position: absolute;
		top: -6px;
		width: 20px;
		height: 20px;
		margin-left: -10px;
		border-radius: 50%;
		background: #fff;
		border: 4px solid var(--placar-anel);
		box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3);
		transition: left 0.4s ease;
	}
	.rotulos {
		display: flex;
		font-size: 11px;
		font-weight: 600;
		color: var(--placar-mu);
	}
	.rotulos span {
		white-space: nowrap;
	}
</style>
