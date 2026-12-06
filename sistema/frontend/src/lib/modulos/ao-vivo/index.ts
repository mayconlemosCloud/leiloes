// Fachada do módulo: quem é de fora importa só daqui, por '#modulos/ao-vivo'.
export { default as Placar } from './Placar.svelte';
export { PlacarAoVivo, type Placar as DadosDoPlacar } from './placar-ao-vivo.svelte.ts';
export { codigoVideo, leituraNoTempo, type Gravacao } from './gravacao.ts';
