// A tela só FORMATA dinheiro. Toda conta (pagaria, comissão, cortes) vem pronta do servidor.

const inteiro = new Intl.NumberFormat('pt-BR', {
	style: 'currency',
	currency: 'BRL',
	maximumFractionDigits: 0,
	roundingMode: 'trunc' // nunca arredonda para cima: R$ 14.428,57 aparece como R$ 14.428
});

const centavos = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });

/** R$ 12.800 (sem centavos, como no placar). Vazio vira travessão. */
export function reais(valor: number | null | undefined): string {
	return valor == null ? '—' : inteiro.format(valor);
}

/** R$ 14.428,57 (quando o centavo importa, como no relatório). */
export function reaisComCentavos(valor: number | null | undefined): string {
	return valor == null ? '—' : centavos.format(valor);
}

/** 5 → "5%", 2.5 → "2,5%". */
export function porcento(valor: number | null | undefined): string {
	return valor == null ? '—' : `${valor.toLocaleString('pt-BR', { maximumFractionDigits: 2 })}%`;
}
