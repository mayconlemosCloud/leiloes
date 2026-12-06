// Fachada do módulo: quem é de fora importa só daqui (regra conferida pelo ESLint).
export { default as StatusRelatorio } from './StatusRelatorio.svelte';
export { default as MargemNoPlacar } from './MargemNoPlacar.svelte';
export { default as RevendaFaixas } from './RevendaFaixas.svelte';
export { default as ReguaDeLance } from './ReguaDeLance.svelte';
export { default as SeComprar } from './SeComprar.svelte';
export { default as ComparativoOlx } from './ComparativoOlx.svelte';
export { default as ConversaDoLote } from './ConversaDoLote.svelte';
export {
	carregarRelatorio,
	carregarRevenda,
	RevendaAoVivo,
	type Revenda,
	RelatoriosDosLotes,
	type RelatorioCompleto
} from './relatorios.svelte.ts';
export { descrever, ha, type StatusRelatorio as Status } from './estados.ts';
export { situacao, SITUACOES, type Cortes, type Situacao } from './situacao.ts';
