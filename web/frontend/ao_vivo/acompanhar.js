// Acompanha a live: a cada 2 s lê o quadro (aba compartilhada ou vídeo), decide o lote e monta o card.
// Regras de decisão puras (sem DOM), para poder testar no node.

import { conferir, interpretar } from '../comum/leitura.js';
import { interpretarItens } from '../comum/leitura_livre.js';
import { avaliar } from '../comum/limite.js';

export const INTERVALO_MS = 2000;

// Lote só troca quando a mesma leitura nova aparece 2 vezes seguidas (evita piscar com erro do OCR).
// O primeiro lote lido entra direto. Lote digitado à mão manda até a pessoa voltar ao automático.
export function novoEstado() {
  return { lote: null, candidato: null, lance: null, inicial: null, fase: null, manual: false, lanceManual: null, leituras: 0, falhas: 0 };
}

export function aplicarLeitura(estado, r) {
  const e = { ...estado, leituras: estado.leituras + 1 };
  if (!r || r.lote == null) {
    e.falhas = estado.falhas + 1;
    return e;
  }
  e.falhas = 0;
  if (e.manual) return e;
  if (e.lote == null || r.lote === e.lote) {
    if (e.lote !== r.lote) { e.lanceManual = null; }
    e.lote = r.lote;
    e.candidato = null;
  } else if (e.candidato === r.lote) {
    e.lote = r.lote;
    e.candidato = null;
    e.lanceManual = null;
  } else {
    e.candidato = r.lote;
    return e;                                  // ainda não troca: lance/fase continuam do lote atual
  }
  e.lance = r.lance;
  e.inicial = r.inicial;
  e.fase = r.fase;
  return e;
}

export function lerTextos(textos, titulos) {
  return conferir(interpretar(textos), titulos);
}

// leitura sem molde (PaddleOCR): itens com texto e posição
export function lerItens(itens, titulos) {
  return conferir(interpretarItens(itens), titulos);
}

// card do lote atual: dados do catálogo + conta do limite com o lance que está valendo
export function montarCard(estado, lotes, margem) {
  const lote = estado.lote == null ? null : lotes[estado.lote];
  if (!lote) return { lote: estado.lote, desconhecido: estado.lote != null };
  const lance = estado.lanceManual ?? estado.lance;
  const conta = avaliar(lote.fipe, lote.taxa, lance, margem);
  return {
    ...lote, lote: estado.lote, lance, inicial: estado.inicial, fase: estado.fase, manual: estado.manual,
    ...conta,
    // sem lance ainda: mostra quanto pagaria se ganhasse pelo lance inicial
    totalPeloInicial: lance == null && estado.inicial != null ? avaliar(lote.fipe, lote.taxa, estado.inicial).totalPago : null,
  };
}

export const brl = (v) => v == null ? '—' : 'R$ ' + Math.round(v).toLocaleString('pt-BR');

// A DECISÃO do card (a única cor forte, sempre com a palavra). Vale o lance; sem lance, o lance inicial.
// Sinistro/documento NÃO entram aqui: são avisos, quem decide é a pessoa.
const FECHADAS = /VENDIDO|SEM LICITANTE|RETIRADO|REPASSE/;
export function decidir(c) {
  const valor = c.lance ?? c.inicial;
  if (FECHADAS.test(c.fase || '')) return { k: 'fim', t: `ENCERRADO · ${c.fase.toLowerCase()}`, s: valor != null ? `último valor ${brl(valor)}` : 'sem lance' };
  if (!c.limitePessoal) return { k: 'sem', t: 'SEM LIMITE', s: c.fipe ? `FIPE ${brl(c.fipe)}` : 'sem FIPE deste carro' };
  if (valor == null) return { k: 'sem', t: `LIMITE ${brl(c.limitePessoal)}`, s: 'aguardando o lance' };
  const sobra = c.limitePessoal - valor, pct = valor / c.limitePessoal;
  if (pct <= 0.70 + 1e-9) return { k: 'vale', t: `ÓTIMO · VALE ATÉ ${brl(c.limitePessoal)}`, s: `ainda dá para subir ${brl(sobra)}` };
  if (pct <= 0.85 + 1e-9) return { k: 'bom', t: `BOM · VALE ATÉ ${brl(c.limitePessoal)}`, s: `ainda dá para subir ${brl(sobra)}` };
  if (pct <= 1 + 1e-9) return { k: 'limite', t: 'APERTADO', s: `sobra só ${brl(sobra)} até ${brl(c.limitePessoal)}` };
  return { k: 'nao', t: 'PASSOU · NÃO ENTRE', s: `passou ${brl(-sobra)} do limite de ${brl(c.limitePessoal)}` };
}

// próximos lotes cujo lance inicial cabe no limite (ou marcados com estrela)
export function proximos(lotes, atual, favs = new Set(), margem = null, n = 5) {
  return Object.values(lotes).filter((l) => l.numero > (atual || 0)).sort((a, b) => a.numero - b.numero)
    .map((l) => ({ ...l, ...avaliar(l.fipe, l.taxa, l.lance_inicial, margem) }))
    .filter((l) => favs.has(l.numero) || (l.limitePessoal && l.lance_inicial != null && l.lance_inicial <= l.limitePessoal))
    .slice(0, n);
}
