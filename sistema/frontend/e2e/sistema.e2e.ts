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
	await expect(page.getByText('Análise pronta').first()).toBeVisible({ timeout: 15_000 });
	await expect(page.getByRole('button', { name: 'Refazer análise completa' })).toBeVisible();

	await page.getByRole('link', { name: 'Ver análise' }).click();
	// FIPE 44.468 → analista de teste revende rápido por 80% = 35.574,40 → lance até (35.574,40 − 850) ÷ 1,05
	await expect(page.getByText('lance até R$ 33.070,85')).toBeVisible();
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
