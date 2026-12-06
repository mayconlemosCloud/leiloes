import { defineConfig } from 'vitest/config';
import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';

// No PC a API (Django) roda na 8000 e o Centrifugo na 8001. A tela chama tudo no mesmo endereço
// (/api, /connection) e aqui o Vite repassa: igual ao Caddy em produção, sem CORS.
// 127.0.0.1 e não localhost: no Windows o localhost tenta IPv6 antes e perde 2 s por pedido.
const API = process.env.API_URL ?? 'http://127.0.0.1:8000';
const TEMPO_REAL = process.env.TEMPO_REAL_URL ?? 'ws://127.0.0.1:8001';

// changeOrigin: false mantém o Host da tela (igual ao Caddy em produção). Com o atalho em texto o
// Vite troca o Host pelo da API, e o Django recusa os POSTs (origem 4180 ≠ host 8010: proteção CSRF).
const paraApi = { target: API, changeOrigin: false };
const repasse = {
	'/api': paraApi,
	'/admin': paraApi,
	'/static': paraApi,
	'/connection': { target: TEMPO_REAL, ws: true, changeOrigin: false }
};

export default defineConfig({
	plugins: [
		sveltekit({
			compilerOptions: {
				// Force runes mode for the project, except for libraries. Can be removed in svelte 6.
				runes: ({ filename }) =>
					filename.split(/[/\\]/).includes('node_modules') ? undefined : true
			},
			// Só arquivos estáticos: qualquer servidor (Caddy, CDN) entrega. 200.html atende as rotas.
			adapter: adapter({ fallback: '200.html', precompress: true }),
			// o sistema ligado (sistema.ps1) usa uma pasta só dele: os testes e o código em edição não
			// trocam a tela que está aberta. Só muda ao desligar e ligar.
			outDir: process.env.SAIDA_TELA ?? '.svelte-kit'
		})
	],
	server: { proxy: repasse },
	preview: { proxy: repasse },
	test: {
		expect: { requireAssertions: true },
		projects: [
			{
				extends: './vite.config.ts',
				test: {
					name: 'server',
					environment: 'node',
					include: ['src/**/*.{test,spec}.{js,ts}'],
					exclude: ['src/**/*.svelte.{test,spec}.{js,ts}']
				}
			}
		]
	}
});
