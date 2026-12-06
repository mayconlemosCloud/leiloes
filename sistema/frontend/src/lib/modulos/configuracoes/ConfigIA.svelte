<script lang="ts">
	// Só a equipe: qual IA faz a Análise completa e a pesquisa de preço, qual modelo e (na API) a chave.
	// A chave inteira nunca volta do servidor: a tela só vê o final (…1234).
	import { api, pegar, FalhaDaApi, type Esquema } from '#lib/api/cliente.ts';
	import Botao from '#lib/ui/Botao.svelte';

	type Config = Esquema<'ConfigIASaida'>;
	type Modelo = Esquema<'Modelo'>;

	let config = $state<Config | null>(null);
	let provedor = $state('');
	let modelo = $state('');
	let chave = $state(''); // só a chave nova digitada; vazia = manter a guardada
	let modelos = $state<Modelo[]>([]);
	let carregandoModelos = $state(false);
	let avisoModelos = $state('');
	let salvando = $state(false);
	let msg = $state('');
	let erro = $state('');

	const escolhido = $derived(config?.provedores.find((p) => p.id === provedor));
	const pronto = (s: string) => /^(Pronto|Chave guardada)/.test(s);

	async function carregar() {
		try {
			config = await pegar(api.GET('/api/configuracoes/ia'));
			provedor = config.provedor;
			modelo = config.modelo;
			await listarModelos();
		} catch (e) {
			erro = e instanceof FalhaDaApi ? e.message : 'Não consegui abrir as configurações.';
		}
	}
	void carregar();

	async function listarModelos() {
		avisoModelos = '';
		modelos = [];
		if (escolhido?.precisa_chave && !chave && !config?.chave) {
			avisoModelos = 'Cole a chave para ver os modelos que ela pode usar.';
			return;
		}
		carregandoModelos = true;
		try {
			modelos = await pegar(
				api.POST('/api/configuracoes/ia/modelos', { body: { provedor, chave } })
			);
			if (modelo && !modelos.some((m) => m.id === modelo)) modelo = '';
			if (!modelo && modelos.length) modelo = (modelos.find((m) => m.padrao) ?? modelos[0]).id;
		} catch (e) {
			avisoModelos = e instanceof FalhaDaApi ? e.message : 'Não consegui ver os modelos agora.';
		} finally {
			carregandoModelos = false;
		}
	}

	function escolher(id: string) {
		if (id === provedor) return;
		provedor = id;
		modelo = '';
		msg = '';
		void listarModelos();
	}

	async function salvar(evento: SubmitEvent) {
		evento.preventDefault();
		erro = '';
		msg = '';
		salvando = true;
		try {
			config = await pegar(
				api.PUT('/api/configuracoes/ia', {
					body: { provedor, modelo, chave: chave ? chave : null }
				})
			);
			chave = '';
			const nome = modelos.find((m) => m.id === modelo)?.nome ?? modelo;
			msg = `Salvo. A próxima análise completa já usa ${escolhido?.nome.split(' (')[0]} · ${nome}.`;
		} catch (e) {
			erro = e instanceof FalhaDaApi ? e.message : 'Não deu para salvar agora.';
		} finally {
			salvando = false;
		}
	}
</script>

{#if config}
	<form class="cfg" onsubmit={salvar}>
		<fieldset>
			<legend>Qual IA faz a análise completa</legend>
			{#each config.provedores as p (p.id)}
				<label class="op" class:on={p.id === provedor}>
					<input
						type="radio"
						name="provedor"
						value={p.id}
						checked={p.id === provedor}
						onchange={() => escolher(p.id)}
					/>
					<span class="txt">
						<b>{p.nome}</b>
						<span class="s">{p.explicacao}</span>
						<span class="sit" class:ok={pronto(p.situacao)}>{p.situacao}</span>
					</span>
				</label>
			{/each}
		</fieldset>

		{#if escolhido?.precisa_chave}
			<label class="campo">
				<span>Chave da OpenAI {config.chave ? `(guardada: ${config.chave})` : ''}</span>
				<input
					type="password"
					bind:value={chave}
					placeholder={config.chave ? 'deixe vazio para manter a guardada' : 'sk-...'}
					autocomplete="off"
					onchange={() => void listarModelos()}
				/>
			</label>
			<details>
				<summary>Como pegar a chave</summary>
				<ol>
					<li>
						Entre em <b>platform.openai.com</b> com a mesma conta do ChatGPT (o login é o mesmo).
					</li>
					<li>
						Em <b>Settings → Billing</b>, ponha um cartão e compre créditos (mínimo de US$ 5). O
						ChatGPT Plus <b>não</b> serve aqui: a API é cobrada à parte, por uso.
					</li>
					<li>Em <b>API keys</b>, clique em <b>Create new secret key</b> e copie.</li>
					<li>Cole aqui. Ela só aparece inteira uma vez lá no site.</li>
				</ol>
			</details>
		{/if}

		<label class="campo">
			<span>Modelo</span>
			<select bind:value={modelo} disabled={carregandoModelos || !modelos.length}>
				{#each modelos as m (m.id)}
					<option value={m.id}>
						{m.nome}{m.padrao ? ' (o que já usa hoje)' : ''}{m.obs ? ` — ${m.obs}` : ''}
					</option>
				{/each}
			</select>
			{#if carregandoModelos}<span class="s">Buscando os modelos…</span>{/if}
			{#if avisoModelos}<span class="s aviso">{avisoModelos}</span>{/if}
		</label>

		{#if erro}<p class="erro" role="alert">{erro}</p>{/if}
		{#if msg}<p class="ok-msg" role="status">{msg}</p>{/if}
		<Botao type="submit" largo ocupado={salvando}>Salvar</Botao>
	</form>
{:else if erro}
	<p class="erro" role="alert">{erro}</p>
{:else}
	<p class="s">Carregando…</p>
{/if}

<style>
	.cfg {
		display: flex;
		flex-direction: column;
		gap: 14px;
	}
	fieldset {
		border: 0;
		padding: 0;
		margin: 0;
		display: flex;
		flex-direction: column;
		gap: 8px;
	}
	legend,
	.campo > span:first-child {
		font-size: 13px;
		font-weight: 700;
		color: var(--tx2);
		margin-bottom: 6px;
	}
	.op {
		display: flex;
		gap: 10px;
		align-items: flex-start;
		padding: 12px 14px;
		border-radius: var(--raio-m);
		background: var(--sup);
		box-shadow: 0 0 0 1px var(--ln);
		cursor: pointer;
	}
	.op.on {
		box-shadow: 0 0 0 2px var(--marca);
	}
	.op input {
		margin-top: 3px;
		accent-color: var(--marca);
	}
	.txt {
		display: flex;
		flex-direction: column;
		gap: 3px;
	}
	.s {
		font-size: 12.5px;
		color: var(--tx2);
	}
	.sit {
		font-size: 12.5px;
		font-weight: 700;
		color: var(--av, #b7791f);
	}
	.sit.ok {
		color: var(--vd, #2f855a);
	}
	.campo {
		display: flex;
		flex-direction: column;
		gap: 4px;
	}
	input[type='password'],
	select {
		height: 48px;
		border-radius: 14px;
		border: 0;
		box-shadow: 0 0 0 1px var(--ln2);
		background: var(--sup);
		color: var(--tx);
		padding: 0 14px;
		font-size: 15px;
	}
	input[type='password']:focus,
	select:focus {
		outline: none;
		box-shadow: 0 0 0 2px var(--marca);
	}
	details {
		font-size: 13.5px;
		color: var(--tx2);
	}
	summary {
		cursor: pointer;
		color: var(--marca);
		font-weight: 700;
	}
	ol {
		margin: 8px 0 0 18px;
		display: flex;
		flex-direction: column;
		gap: 4px;
	}
	.aviso {
		color: var(--av, #b7791f);
	}
	.erro {
		background: var(--rv-s);
		color: var(--rv-t);
		padding: 10px 12px;
		border-radius: 12px;
		font-size: 14px;
	}
	.ok-msg {
		font-size: 14px;
		font-weight: 700;
		color: var(--vd, #2f855a);
	}
</style>
