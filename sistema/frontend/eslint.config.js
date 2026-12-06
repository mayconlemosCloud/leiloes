import prettier from 'eslint-config-prettier';
import path from 'node:path';
import js from '@eslint/js';
import svelte from 'eslint-plugin-svelte';
import { defineConfig, includeIgnoreFile } from 'eslint/config';
import globals from 'globals';
import ts from 'typescript-eslint';

const gitignorePath = path.resolve(import.meta.dirname, '.gitignore');

// Fronteiras da tela (o mesmo papel do import-linter no servidor):
//  - um módulo usa outro só pela fachada: '#modulos/<nome>' (aponta para o index.ts dele,
//    ver "imports" no package.json; '#modulos/x/arquivo' nem resolve);
//  - ninguém entra num módulo por '#lib/modulos/...' nem, de dentro de outro módulo, por "../";
//  - ui, núcleo e api não conhecem módulo nenhum (são eles que usam ui, núcleo e api).
// Regex e não "group": no group vale a sintaxe do .gitignore, onde "#" no começo é comentário
// e a regra nunca casaria (testado: passava sem acusar).
const PELA_FACHADA = {
	regex: '^#lib/modulos(/|$)',
	message: "Use a fachada do módulo: '#modulos/<nome>'."
};

export default defineConfig(
	includeIgnoreFile(gitignorePath),
	{ ignores: ['src/lib/api/gerado/**'] }, // gerado do contrato: não se edita à mão
	js.configs.recommended,
	ts.configs.recommendedTypeChecked,
	svelte.configs.recommended,
	prettier,
	svelte.configs.prettier,
	{
		languageOptions: {
			parserOptions: { projectService: true },
			globals: { ...globals.browser, ...globals.node }
		},
		rules: {
			// typescript-eslint strongly recommend that you do not use the no-undef lint rule on TypeScript projects.
			// see: https://typescript-eslint.io/troubleshooting/faqs/eslint/#i-get-errors-from-the-no-undef-rule-about-global-variables-not-being-defined-even-though-there-are-no-typescript-errors
			'no-undef': 'off'
		}
	},
	{
		files: ['**/*.svelte', '**/*.svelte.ts', '**/*.svelte.js'],
		languageOptions: {
			parserOptions: {
				projectService: true,
				extraFileExtensions: ['.svelte'],
				parser: ts.parser
			}
		}
	},
	{
		files: ['src/**/*.ts', 'src/**/*.svelte'],
		rules: { 'no-restricted-imports': ['error', { patterns: [PELA_FACHADA] }] }
	},
	{
		files: ['src/lib/modulos/**'],
		ignores: ['**/*.test.ts'], // testes podem ler os casos compartilhados em sistema/contrato
		rules: {
			'no-restricted-imports': [
				'error',
				{
					patterns: [
						PELA_FACHADA,
						{ group: ['../*'], message: 'Para usar outro módulo, importe a fachada dele.' }
					]
				}
			]
		}
	},
	{
		files: ['src/lib/ui/**', 'src/lib/nucleo/**', 'src/lib/api/**'],
		rules: {
			'no-restricted-imports': [
				'error',
				{
					patterns: [
						{
							regex: '^#(lib/)?modulos(/|$)',
							message: 'ui, núcleo e api não conhecem os módulos.'
						}
					]
				}
			]
		}
	}
);
