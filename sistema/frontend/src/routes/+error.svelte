<script lang="ts">
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
</script>

<section class="erro">
	<h1>{page.status === 404 ? 'Não encontrado' : 'Algo deu errado'}</h1>
	<p>{page.error?.message ?? 'Tente de novo em instantes.'}</p>
	<a href={resolve('/')}>Voltar para os leilões</a>
</section>

<style>
	.erro {
		padding: 64px 20px;
		display: flex;
		flex-direction: column;
		gap: 10px;
	}
	h1 {
		font-size: 24px;
		font-weight: 800;
	}
	p {
		color: var(--tx2);
	}
</style>
