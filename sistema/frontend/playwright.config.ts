import { defineConfig, devices } from '@playwright/test';

// Testes de ponta a ponta no navegador, como a pessoa usa: celular, Chrome, pt-BR.
// Sobem o sistema inteiro com banco próprio (e2e.sqlite3, zerado a cada vez) e portas próprias,
// para não mexer no que está rodando no PC: API 8010, tela 4180.
const API = 'http://127.0.0.1:8010';
const TELA = 'http://127.0.0.1:4180';
const BANCO = {
	DATABASE_URL: 'sqlite:///e2e.sqlite3',
	IA_ANALISTA: 'integracoes.tests.analista_de_teste.AnalistaDeTeste',
	IA_CONVERSA: 'integracoes.tests.analista_de_teste.ConversaDeTeste',
	IA_TESTE_PAUSA: '0.15'
};
const naCI = !!process.env.CI;

export default defineConfig({
	testDir: 'e2e',
	testMatch: '**/*.e2e.ts',
	workers: 1, // um banco só: os testes rodam um depois do outro
	forbidOnly: naCI,
	retries: naCI ? 1 : 0,
	reporter: naCI ? 'github' : 'list',
	use: {
		...devices['Pixel 7'],
		channel: naCI ? undefined : 'chrome', // no PC usa o Chrome instalado (não baixa navegador)
		baseURL: TELA,
		locale: 'pt-BR',
		timezoneId: 'America/Sao_Paulo',
		trace: 'retain-on-failure'
	},
	webServer: [
		{
			name: 'API',
			cwd: '../backend',
			command:
				'uv run python manage.py migrate && uv run python manage.py flush --no-input && uv run python manage.py dados_de_teste && uv run python manage.py runserver 127.0.0.1:8010 --noreload',
			url: `${API}/api/contas/eu`,
			env: BANCO,
			reuseExistingServer: false,
			timeout: 120_000
		},
		{
			name: 'Fila',
			cwd: '../backend',
			command: 'uv run python manage.py db_worker --no-reload --queue-name * --interval 0.3',
			wait: { stderr: /Starting worker/ },
			env: BANCO,
			reuseExistingServer: false
		},
		{
			name: 'Tela',
			command:
				'npm run build && npm run preview -- --host 127.0.0.1 --port 4180 --strictPort --bypass-lock',
			url: TELA,
			env: { API_URL: API },
			reuseExistingServer: false,
			timeout: 180_000
		}
	]
});
