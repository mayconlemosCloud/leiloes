// Regra única de estado na tela inteira: o servidor numera cada mudança (versao) e a tela só
// aceita o que for mais novo do que já mostra. Assim uma resposta atrasada da API, ou uma
// mensagem repetida do tempo real, nunca faz o placar ou o status "voltar no tempo".

export interface ComVersao {
	versao: number;
}

export function maisNovo<T extends ComVersao>(atual: T | null | undefined, chegou: T): boolean {
	return atual == null || chegou.versao > atual.versao;
}
