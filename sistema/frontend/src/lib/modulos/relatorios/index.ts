// Fachada do módulo: quem é de fora importa só daqui (regra conferida pelo ESLint).
export { default as StatusRelatorio } from './StatusRelatorio.svelte';
export { default as MargemNoPlacar } from './MargemNoPlacar.svelte';
export { default as RevendaFaixas } from './RevendaFaixas.svelte';
export {
	carregarRelatorio,
	RelatoriosDosLotes,
	type RelatorioCompleto
} from './relatorios.svelte.ts';
export { descrever, ha, type StatusRelatorio as Status } from './estados.ts';
export { situacao, SITUACOES, type Cortes, type Situacao } from './situacao.ts';
