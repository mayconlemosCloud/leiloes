// A DECISÃO DO LANCE (regras puras do lado da página; sem DOM).
// Limite = (FIPE × (1 − desconto) − taxa) / 1,05 (vem pronto do servidor) · ótimo ≤ 70% · bom ≤ 85% · apertado ≤ 100%.
// Total que paga se ganhar = lance + 5% + logística (% do lance, se a seguradora cobra) + taxa. NUNCA frete, transferência ou reparo.
import { R } from './util.js';

export const COMISSAO = 0.05, TAXA_PADRAO = 2350;
const FECHADOS = ['VENDIDO', 'CONDICIONAL', 'REPASSE', 'RETIRADO', 'SEM LICITANTE', 'BAIXA OFERTA'];
const GRAVE = /estrutura|longarina|sinistro|sucata|enchente|alagad|inc[êe]ndio|remarcad|monobloco|perda total|batid|m[ée]dia monta|grande monta/i;

export const fechado = s => FECHADOS.some(x => (s || '').includes(x));
export const taxaDe = l => (l.faixa || {}).taxa || TAXA_PADRAO;
export const logDe = l => (l.faixa || {}).logistica || 0;          // fração (0,05 = 5% do lance)
export const totalSeGanhar = (lance, l) => lance * (1 + COMISSAO + logDe(l)) + taxaDe(l);
export const lanceDoPct = (f, p) => f.fipe ? Math.max(0, (f.fipe * (1 - p / 100) - (f.taxa || TAXA_PADRAO)) / (1 + COMISSAO)) : null;   // logística fica fora do lance (só no total a pagar)
export const contaTxt = l => `lance + 5%${logDe(l) ? ` + logística ${+(logDe(l) * 100).toFixed(1)}%` : ''} + taxa ${R(taxaDe(l))}`;
export const nomeCurto = l => ((l.faixa && l.faixa.nome) || l.titulo || '').replace(/ automático| manual/gi, '').split(' ').slice(0, 4).join(' ');

export function defeitoGrave(l) {
  const f = l.faixa || {};
  if (f.gravidade === 'Grave (motor)') return 'motor danificado';
  if (f.gravidade === 'Estrutural') return 'problema na estrutura';
  const txt = [f.defeitos, f.perfil, l.status, l.titulo].join(' ');
  if (GRAVE.test(txt)) {
    const m = (f.defeitos || '').match(GRAVE);
    if (m && /monta/i.test(m[0])) return 'sinistro (' + m[0].toLowerCase() + ')';
    return m ? 'problema na ' + (/estrutur|longarina|monobloco/i.test(m[0]) ? 'estrutura' : m[0].toLowerCase()) : 'sinistro/sucata';
  }
  if (f.nota != null && f.nota < 4) return 'nota muito baixa (' + f.nota + ')';
  return null;
}

// prefs = { meu(n) -> R$|null, pctLote(n) -> %|null, pctGeral -> %|null }
export function limiteDe(l, prefs) {
  const f = l.faixa || {}, meu = prefs.meu(l.lote);
  if (meu) return { v: meu, origem: prefs.pctLote(l.lote) ? `seu limite (FIPE −${prefs.pctLote(l.lote)}% já com custos)` : 'seu limite' };
  if (prefs.pctGeral != null && f.fipe) return { v: lanceDoPct(f, prefs.pctGeral), origem: `seu limite geral (FIPE −${prefs.pctGeral}% já com custos)` };
  if (!f.maximo) return { v: null, origem: '' };
  // a análise diz "só vale na faixa de lance bom": o limite cai para o lance bom
  if (/faixa de lance bom|só vale .*bom/i.test(f.opiniao || '')) return { v: f.bom, origem: 'limite reduzido pelo defeito' };
  return { v: f.maximo, origem: f.estimada ? 'estimado só pela FIPE' : 'limite da análise' };
}

// -> { k: vale|limite|nao|evite|sem|fim, t: palavra, s: motivo }
export function decidir(l, prefs) {
  const f = l.faixa || {};
  if (fechado(l.status)) return { k: 'fim', t: 'ENCERRADO', s: l.status.toLowerCase() };
  const grave = defeitoGrave(l);
  if (grave) return { k: 'evite', t: 'EVITE', s: grave.charAt(0).toUpperCase() + grave.slice(1) };
  const lim = limiteDe(l, prefs);
  if (!lim.v) return { k: 'sem', t: 'SEM ANÁLISE', s: l.aviso ? l.aviso.charAt(0).toUpperCase() + l.aviso.slice(1) : f.fipe ? `FIPE ${R(f.fipe)}` : 'Sem dados deste veículo' };
  if (l.valor <= lim.v * 0.85) return { k: 'vale', t: `VALE ATÉ ${R(lim.v)}`, s: `Ainda dá para subir ${R(lim.v - l.valor)}` };
  if (l.valor <= lim.v) return { k: 'limite', t: 'NO LIMITE', s: `Sobra só ${R(lim.v - l.valor)} até ${R(lim.v)}` };
  return { k: 'nao', t: 'NÃO ENTRE', s: `Passou ${R(l.valor - lim.v)} do limite de ${R(lim.v)}` };
}

// riscos que a pessoa precisa ver ANTES de dar lance (texto curto, sem cor forte)
export function riscos(l, extra = {}) {
  const f = l.faixa || {}, a = [];
  if (f.documento && !/^normal$/i.test(f.documento)) a.push('Documento: ' + f.documento);
  if (extra.condicional) a.push('Condicional: o banco ainda precisa aceitar o valor');
  if (f.estimada && /^estimativa/i.test(f.defeitos || 'estimativa')) a.push('Só estimativa pela FIPE: ninguém leu a ficha (defeitos/documento)');
  if (f.fipe_confere === false) a.push('Versão FIPE não confere com o título do lote');
  if (f.maximo && !f.estimada && f.taxa_lida === false) a.push('Taxa do lote não lida (usando R$ 2.350)');
  if (f.nome && !f.estimada && !f.km) a.push('Quilometragem não informada');
  return a;
}
