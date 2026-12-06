// Regra pura do tema (testável sem navegador). Quem aplica na página é tema.svelte.ts.
// As chaves batem com o script do app.html, que aplica antes do primeiro desenho.

export type EscolhaDeTema = 'automatico' | 'claro' | 'escuro';
export type Tema = 'claro' | 'escuro';

export const CHAVE_DO_TEMA = 'tema';

export const ESCOLHAS_DE_TEMA: { valor: EscolhaDeTema; nome: string }[] = [
	{ valor: 'automatico', nome: 'Automático' },
	{ valor: 'claro', nome: 'Claro' },
	{ valor: 'escuro', nome: 'Escuro' }
];

export function resolverTema(escolha: EscolhaDeTema, celularNoEscuro: boolean): Tema {
	if (escolha === 'automatico') return celularNoEscuro ? 'escuro' : 'claro';
	return escolha;
}

export function escolhaValida(valor: string | null): EscolhaDeTema {
	return valor === 'claro' || valor === 'escuro' ? valor : 'automatico';
}
