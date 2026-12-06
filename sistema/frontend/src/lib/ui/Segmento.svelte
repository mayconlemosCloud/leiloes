<script lang="ts" generics="Valor extends string">
	// Escolha de uma opção entre poucas (ex.: Automático / Claro / Escuro).

	let {
		opcoes,
		valor,
		rotulo,
		aoEscolher
	}: {
		opcoes: { valor: Valor; nome: string }[];
		valor: Valor;
		rotulo: string;
		aoEscolher: (valor: Valor) => void;
	} = $props();
</script>

<div class="segmento" role="radiogroup" aria-label={rotulo}>
	{#each opcoes as opcao (opcao.valor)}
		<button
			type="button"
			role="radio"
			aria-checked={opcao.valor === valor}
			class:on={opcao.valor === valor}
			onclick={() => aoEscolher(opcao.valor)}
		>
			{opcao.nome}
		</button>
	{/each}
</div>

<style>
	.segmento {
		display: flex;
		gap: 6px;
		background: var(--sup3);
		border-radius: var(--raio-s);
		padding: 4px;
	}
	button {
		flex: 1;
		border: 0;
		background: transparent;
		padding: 9px 0;
		border-radius: 11px;
		font-size: 13.5px;
		font-weight: 700;
		color: var(--tx2);
		cursor: pointer;
	}
	.on {
		background: var(--sup-alta);
		color: var(--tx);
		box-shadow: 0 1px 3px rgba(0, 0, 0, 0.14);
	}
</style>
