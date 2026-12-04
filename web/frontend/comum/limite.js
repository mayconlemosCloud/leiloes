// Limite de lance: só FIPE e taxas. Mesma conta de apps/limite/calculo.py (mesmos casos de teste).
//   limite     = (FIPE − taxa) ÷ 1,05
//   total pago = lance + 5% + taxa
//   faixa      = lance ÷ limite -> ótimo ≤ 70% · bom ≤ 85% · apertado ≤ 100% · passou
// Sinistro, documento e estado não mexem no limite: são avisos, a pessoa decide.

export const COMISSAO = 0.05;
export const FAIXAS = [['otimo', 0.70], ['bom', 0.85], ['apertado', 1.00]];

const reais = (v) => Math.round(v * 100 + Number.EPSILON * 100) / 100;

export function limite(fipe, taxa = 0) {
  if (!fipe || fipe <= 0) return null;
  return reais(Math.max(fipe - (taxa || 0), 0) / (1 + COMISSAO));
}

export function totalPago(lance, taxa = 0) {
  if (lance == null) return null;
  return reais(lance * (1 + COMISSAO) + (taxa || 0));
}

export function faixa(lance, teto) {
  if (lance == null || !teto) return null;
  const razao = lance / teto;
  for (const [nome, ate] of FAIXAS) if (razao <= ate + 1e-12) return nome;
  return 'passou';
}

export function avaliar(fipe, taxa = 0, lance = null, margem = null) {
  if (margem != null && !(margem > 0 && margem <= 1)) throw new Error('margem deve ficar entre 0 e 1');
  const teto = limite(fipe, taxa);
  const tetoPessoal = teto != null && margem != null ? reais(teto * margem) : teto;
  return {
    limite: teto,
    limitePessoal: tetoPessoal,
    totalPago: totalPago(lance, taxa),
    faixa: faixa(lance, tetoPessoal),
    percentual: lance == null || !tetoPessoal ? null : reais((lance / tetoPessoal) * 100),
  };
}
