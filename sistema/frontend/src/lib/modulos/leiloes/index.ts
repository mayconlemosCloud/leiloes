// Fachada do módulo: quem é de fora importa só daqui (regra conferida pelo ESLint).
export {
	carregarAgenda,
	carregarLeiloes,
	favoritar,
	type Agenda,
	type LeilaoNaLista,
	type LoteNaAgenda
} from './leiloes.ts';
export { buscar, trecho } from './busca.ts';
export { default as FrescorLances } from './FrescorLances.svelte';
export {
	fotos,
	importarDeNovo,
	leitor,
	noPainel,
	pedirAnalise,
	trazerDoPainel,
	type Guardado,
	lerLotes,
	lotesEmTexto,
	salvarLeilao,
	salvarLotes,
	type Leitor,
	type LeilaoNovo
} from './cadastro.ts';
