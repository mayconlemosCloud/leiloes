import { expect, test, type Page } from '@playwright/test';

// O sistema inteiro de verdade: tela (build), API, fila e banco próprios (ver playwright.config.ts).
// Os dados são de teste (comando dados_de_teste, só no banco e2e) e a IA é o analista de teste.
const API = 'http://127.0.0.1:8010';
const SENHA_DEMO = process.env.DEMO_SENHA ?? 'demo-local-123';

async function leilaoDeTeste(page: Page): Promise<number> {
	const lista = (await (await page.request.get(`${API}/api/leiloes/`)).json()) as { id: number }[];
	return lista[0].id;
}

async function entrar(page: Page) {
	await page.goto('/entrar');
	await page.getByLabel('Usuário').fill('demo');
	await page.getByLabel('Senha').fill(SENHA_DEMO);
	await page.getByRole('button', { name: 'Entrar' }).click();
	await expect(page.getByRole('heading', { name: 'Leilões', level: 1 })).toBeVisible();
}

async function abrirLote(page: Page, busca: string) {
	await page.getByPlaceholder('Ir para o lote').fill(busca);
	await expect(page.getByRole('list').getByRole('button')).toHaveCount(1);
	await page.getByRole('list').getByRole('button').click();
}

test('sem entrar, vai para a tela de entrar', async ({ page }) => {
	await page.goto('/');
	await expect(page).toHaveURL(/\/entrar/);
});

test('escolhe o leilão, vê os lotes e busca um', async ({ page }) => {
	await entrar(page);
	await page.getByRole('link', { name: /Leilão de teste/ }).click();
	await expect(page.getByRole('tab', { name: 'Todos · 7' })).toBeVisible();

	await page.getByPlaceholder('Ir para o lote').fill('gol 2016');
	await expect(page.getByText('1 lote achado', { exact: false })).toHaveCount(1); // aviso para leitor de tela
	await expect(page.getByRole('list').getByRole('button')).toHaveCount(1);
	await expect(page.getByRole('list').getByRole('button')).toContainText('VW Gol Track');
});

test('tema escuro fica guardado e o automático segue o celular', async ({ page }) => {
	await page.emulateMedia({ colorScheme: 'light' });
	await entrar(page);
	await page.goto('/conta');
	const html = page.locator('html');
	await expect(html).toHaveAttribute('data-tema', 'claro');

	await page.getByRole('radio', { name: 'Escuro' }).click();
	await expect(html).toHaveAttribute('data-tema', 'escuro');
	await page.reload();
	await expect(html).toHaveAttribute('data-tema', 'escuro'); // aplicado antes do primeiro desenho

	await page.getByRole('radio', { name: 'Automático' }).click();
	await page.emulateMedia({ colorScheme: 'dark' });
	await expect(html).toHaveAttribute('data-tema', 'escuro');
	await page.emulateMedia({ colorScheme: 'light' });
	await expect(html).toHaveAttribute('data-tema', 'claro');
});

test('a equipe pede a análise completa, vê a IA trabalhando e pode refazer', async ({ page }) => {
	test.setTimeout(60_000); // análise + conversa sobre ela
	await entrar(page);
	await page.goto(`/leilao/${await leilaoDeTeste(page)}`);
	await abrirLote(page, 'gol 2016');
	await page.getByRole('radio', { name: 'Relatório' }).click();

	// equipe não usa crédito: o botão não fala em crédito
	await page.getByRole('button', { name: 'Análise completa com IA', exact: true }).click();
	// o que a IA está fazendo aparece na tela enquanto ela trabalha
	await expect(
		page
			.getByRole('status')
			.filter({ hasText: 'Análise completa · Lote' })
			.getByText(/Olhando a foto \d+ de 15/)
	).toBeVisible();
	// protótipo v6: as etapas feitas com ✓, quem está fazendo e o tempo
	const ficha = page.getByRole('complementary', { name: /Detalhe do lote/ });
	// a etapa mais recente feita fica à vista (as antigas recolhem)
	await expect(ficha.getByText(/✓ Olhando a foto \d+ de 15/).last()).toBeVisible();
	await expect(ficha.getByText(/Fazendo: IA de teste · começou há/)).toBeVisible();
	if (process.env.PRINTS) await page.screenshot({ path: `${process.env.PRINTS}/gerando.png` });
	await expect(page.getByText('Análise pronta').first()).toBeVisible({ timeout: 15_000 });
	await expect(ficha.getByText('Feita por IA de teste')).toBeVisible();
	if (process.env.PRINTS) await page.screenshot({ path: `${process.env.PRINTS}/pronta.png` });
	await expect(page.getByRole('button', { name: 'Refazer análise completa' })).toBeVisible();

	// as 4 faixas de revenda na ficha, com a que a IA espera destacada
	const revenda = ficha.getByRole('region', { name: 'Por quanto você revende' });
	await expect(revenda.getByText('A IA acha que vende aqui:')).toBeVisible();
	if (process.env.PRINTS) await page.screenshot({ path: `${process.env.PRINTS}/faixas.png` });

	await page.getByRole('link', { name: 'Ver análise' }).click();
	// analista de teste: 6 anúncios comuns em volta da FIPE 44.468, carro limpo (−20%) →
	// preço do meio 35.574,40 − 5% de negociação = 33.795,68 → faixa Boa revende por R$ 33.800
	const completo = page.getByRole('region', { name: 'Por quanto você revende' });
	await expect(completo.getByText('Estimado')).toBeVisible();
	await expect(completo.getByText('R$ 33.800').first()).toBeVisible();
	await expect(page.getByText('Até quanto dar de lance')).toHaveCount(0); // a margem antiga sai
	if (process.env.PRINTS) {
		await page.setViewportSize({ width: 1280, height: 900 });
		await page.screenshot({
			path: `${process.env.PRINTS}/relatorio-computador.png`,
			fullPage: true
		});
	}

	// perguntar sobre cada bloco (protótipo design/prototipo-perguntar-analise.html)
	// no computador a conversa fica ao lado: dá para trocar de bloco sem fechar
	await page.setViewportSize({ width: 1280, height: 900 });
	await page.getByRole('button', { name: 'Perguntar sobre até quanto dar de lance' }).click();
	const conversa = page.getByRole('complementary', { name: 'Perguntar sobre a análise' });
	await expect(conversa.getByText('sobre: Até quanto dar de lance')).toBeVisible();
	await conversa.getByRole('button', { name: 'Por que esse lance máximo?' }).click();
	// a IA recebe o bloco e o "vende por" do sistema (IA de teste repete o que recebeu)
	await expect(
		conversa.getByText(/Sobre Até quanto dar de lance: vendendo normal, 33/)
	).toBeVisible({
		timeout: 15_000
	});
	await expect(conversa.getByText('base: conta do sistema')).toBeVisible();
	// trocou de bloco: a conversa continua, com um separador
	await page.getByRole('button', { name: 'Perguntar sobre parecer sobre o lote' }).click();
	await conversa.getByLabel('Sua pergunta').fill('Esse veredito está errado?');
	await conversa.getByRole('button', { name: 'Enviar' }).click();
	await expect(conversa.getByText('— sobre: Parecer sobre o lote —')).toBeVisible();
	await expect(conversa.getByRole('button', { name: '↻ Corrigir a análise com isso' })).toBeVisible(
		{
			timeout: 15_000
		}
	);
	if (process.env.PRINTS)
		await page.screenshot({ path: `${process.env.PRINTS}/conversa-computador.png` });
	await page.setViewportSize({ width: 390, height: 844 });
	if (process.env.PRINTS)
		await page.screenshot({ path: `${process.env.PRINTS}/conversa-celular.png` });
	await conversa.getByRole('button', { name: 'Fechar', exact: true }).click();
	await expect(conversa).toHaveCount(0);
});

test('a equipe muda as premissas de revenda', async ({ page }) => {
	await entrar(page);
	await page.goto('/configuracoes');
	await expect(page.getByRole('heading', { name: 'Premissas de revenda' })).toBeVisible();
	if (process.env.PRINTS)
		await page.screenshot({ path: `${process.env.PRINTS}/premissas.png`, fullPage: true });
	const boa = page.getByRole('spinbutton', { name: /Boa/ });
	await expect(boa).toHaveValue('5');
	await boa.fill('6');
	await page.getByRole('button', { name: 'Salvar premissas' }).click();
	await expect(page.getByText('Salvo. Os relatórios já mostram')).toBeVisible();
	await page.reload();
	await expect(page.getByRole('spinbutton', { name: /Boa/ })).toHaveValue('6');
	await page.getByRole('spinbutton', { name: /Boa/ }).fill('5'); // devolve (banco e2e)
	await page.getByRole('button', { name: 'Salvar premissas' }).click();
	await expect(page.getByText('Salvo. Os relatórios já mostram')).toBeVisible();
});

test('placar ao vivo recebe a leitura e mostra o "você pagaria"', async ({ page }) => {
	await entrar(page);
	const leilao = await leilaoDeTeste(page);
	await page.goto(`/leilao/${leilao}`);
	await expect(page.getByText('Esperando o próximo lote')).toBeVisible();

	// o leitor da live manda duas leituras iguais (uma só não troca o carro)
	for (let i = 0; i < 2; i++) {
		const r = await page.request.post(`${API}/api/ao-vivo/${leilao}/leituras`, {
			headers: { 'X-Leitor-Chave': 'leitor-do-pc' },
			data: { lote: 28, lance: 12800, fase: 'disputa' }
		});
		expect(r.ok()).toBe(true);
	}

	const placar = page.getByRole('region', { name: 'Placar ao vivo' });
	await expect(placar.getByText('Lote 28')).toBeVisible({ timeout: 5_000 });
	await expect(placar.getByText('Honda PCX 160')).toBeVisible();
	await expect(placar.getByText('R$ 12.800')).toBeVisible();
	// 12.800 de lance + 640 de comissão (5%) + 850 de taxa
	await expect(placar.getByText('R$ 14.290')).toBeVisible();
});

test('no computador a lista e o relatório explicam quando a IA recusou o pedido', async ({
	page
}) => {
	await page.setViewportSize({ width: 1440, height: 900 });
	await entrar(page);
	const leilao = await leilaoDeTeste(page);
	const resposta = await page.request.get(`${API}/api/leiloes/${leilao}/agenda`);
	const agenda = (await resposta.json()) as { lotes: { id: number; titulo: string }[] };
	const lote = agenda.lotes.find((l) => l.titulo.toLowerCase().includes('gol'))!;
	await page.route('**/api/relatorios/status?*', (route) =>
		route.fulfill({
			json: [
				{
					lote_id: lote.id,
					estado: 'falhou',
					passo: 0,
					total: 0,
					agora: "You've hit your monthly spend limit",
					versao: 5,
					meu: true
				}
			]
		})
	);
	await page.goto(`/leilao/${leilao}`);
	await expect(page.getByRole('list').getByText('Não deu certo')).toBeVisible();
	await page.getByRole('button', { name: 'Abrir ficha do lote' }).click();
	await page.getByRole('radio', { name: 'Relatório' }).click();
	await expect(page.getByRole('button', { name: 'Tentar de novo' })).toBeVisible();
	await expect(page.getByRole('link', { name: 'Ver no site do leiloeiro' })).toHaveCount(0);
});

test('atualizar os lances da lista marca quem subiu até abrir a ficha', async ({ page }) => {
	// A leitura do site é testada no backend (site falso). Aqui só a tela: o leilão de teste não tem
	// site, então a resposta da agenda e a do "atualizar" são simuladas na rede.
	await entrar(page);
	const leilao = await leilaoDeTeste(page);
	const agenda = (await (await page.request.get(`${API}/api/leiloes/${leilao}/agenda`)).json()) as {
		lotes: { id: number; titulo: string }[];
	};
	const alvo = agenda.lotes[0];
	await page.route(`**/api/leiloes/${leilao}/agenda`, async (rota) => {
		const r = await rota.fetch();
		await rota.fulfill({
			response: r,
			json: { ...((await r.json()) as object), atualiza_lances: true }
		});
	});
	await page.route(`**/api/leiloes/${leilao}/lances`, (rota) =>
		rota.fulfill({ json: { lances_em: new Date().toISOString(), novos: [alvo.id], leu: true } })
	);
	await page.goto(`/leilao/${leilao}`);
	await page.getByRole('tab', { name: /Todos/ }).click();
	await expect(page.getByText('Lances de quando o leilão foi importado')).toBeVisible();

	await page.getByRole('button', { name: '↻ Atualizar' }).click();
	await expect(page.getByRole('status').filter({ hasText: '1 lance novo' })).toBeVisible();
	const item = page.getByRole('list').getByRole('button', { name: new RegExp(alvo.titulo) });
	await expect(item).toContainText('↑ subiu');
	if (process.env.PRINTS)
		await page.screenshot({ path: `${process.env.PRINTS}/lances-atualizados.png` });

	await item.click();
	// o mesmo "Atualizar" no topo da ficha, para todas as abas (sem o automático duplicado)
	const ficha = page.getByRole('complementary', { name: /Detalhe do lote/ });
	await ficha.getByRole('button', { name: '↻ Atualizar' }).click();
	await expect(ficha.getByRole('status').filter({ hasText: '1 lance novo' })).toBeVisible();
	if (process.env.PRINTS)
		await ficha.screenshot({ path: `${process.env.PRINTS}/ficha-atualizar.png` });
	await page.keyboard.press('Escape');
	await expect(page.getByText('↑ subiu')).toHaveCount(0);
});

// por último: deixa o placar no lote 30 (os outros testes esperam o placar vazio)
test('calculadora ao vivo: régua do lance, simulador e comparativo da OLX', async ({ page }) => {
	await entrar(page);
	const leilao = await leilaoDeTeste(page);
	await page.goto(`/leilao/${leilao}`);
	// o Gol (lote 30) já tem a análise completa do teste anterior: 6 anúncios comuns da OLX
	for (let i = 0; i < 2; i++) {
		await page.request.post(`${API}/api/ao-vivo/${leilao}/leituras`, {
			headers: { 'X-Leitor-Chave': 'leitor-do-pc' },
			data: { lote: 30, lance: 20000, fase: 'disputa' }
		});
	}
	const placar = page.getByRole('region', { name: 'Placar ao vivo' });
	await expect(placar.getByText('R$ 20.000').first()).toBeVisible({ timeout: 5_000 });
	await expect(
		placar.getByRole('img', { name: /Lance R\$ 20\.000: (Ótimo|Bom|Apertado|Ultrapassou)/ })
	).toBeVisible();
	const compra = page.getByRole('region', { name: 'Se comprar nesse lance' });
	// a tabela que o usuário pediu: conta do que pagaria e vende por / pagou / lucro
	await expect(compra).toContainText(
		'R$ 20.000 de lance + R$ 1.000 de comissão + R$ 850 de taxa = R$ 21.850'
	);
	await expect(compra.getByRole('columnheader', { name: 'Lucro' })).toBeVisible();
	await expect(compra.getByRole('row')).toHaveCount(5); // cabeçalho + 4 formas de vender
	await expect(compra).toContainText('Resumo:');
	await compra.getByLabel('Lance para simular').fill('30.000');
	await expect(compra.getByRole('status')).toContainText('Pagaria R$ 32.350'); // 30.000 + 5% + 850
	if (process.env.PRINTS)
		await page.screenshot({ path: `${process.env.PRINTS}/ao-vivo.png`, fullPage: true });

	await abrirLote(page, 'gol 2016');
	await page.getByRole('radio', { name: 'Conta' }).click();
	// a tabela de lucro também fica na ficha (vale antes do leilão, com o lance do site)
	const naFicha = page.getByRole('region', { name: 'Se comprar nesse lance' }).last();
	await expect(naFicha.getByRole('columnheader', { name: 'Lucro' })).toBeVisible();
	const comp = page.getByRole('region', { name: 'Contra quem você disputa na OLX' });
	await expect(comp.getByText('O seu precisa sair por cerca de')).toBeVisible();
	await expect(comp.getByText('Lucro mínimo considerado')).toBeVisible();
	if (process.env.PRINTS)
		await page.screenshot({ path: `${process.env.PRINTS}/conta.png`, fullPage: true });
});
