// Leitura SEM molde: a IA (PaddleOCR) devolve todos os textos do quadro com a posição (fração 0..1).
// Aqui achamos lote, lance, lance inicial, fase e título pelo conteúdo e pela vizinhança dos rótulos
// ("Lote:" com o número embaixo ou ao lado, "R$" maior = lance da caixa etc.). Serve para qualquer layout parecido.

import { FASES, normalizaFase, valor } from './leitura.js';

const RX_REAIS = /R\s?[$S5]\s?[\d.]+,\d\d/;
const RX_TITULO = /^[A-Z][A-Z0-9 .\-]{1,20}\/[A-Z0-9]/;          // MARCA/MODELO como os leiloeiros escrevem

const altura = (i) => i.y1 - i.y0;

// valor logo abaixo (mesma coluna) ou logo à direita (mesma linha) do rótulo
function vizinho(rotulo, itens, aceita) {
  const candidatos = itens.filter((i) => i !== rotulo && aceita(i)).map((i) => {
    const abaixo = i.y0 >= rotulo.y0 + altura(rotulo) * 0.5 && i.y0 - rotulo.y1 < altura(rotulo) * 3 && Math.abs(i.x0 - rotulo.x0) < 0.04;
    const direita = Math.abs(i.y0 - rotulo.y0) < altura(rotulo) * 0.8 && i.x0 >= rotulo.x1 - 0.005 && i.x0 - rotulo.x1 < 0.08;
    return { i, ok: abaixo || direita, dist: Math.hypot(i.x0 - rotulo.x0, i.y0 - rotulo.y0) };
  }).filter((c) => c.ok).sort((a, b) => a.dist - b.dist);
  return candidatos.length ? candidatos[0].i : null;
}

function achaLote(itens) {
  for (const i of itens) {                                // "Lote: 040" num texto só
    const m = i.texto.match(/lote\D{0,6}(\d{1,4})\b/i);
    if (m) return parseInt(m[1], 10);
  }
  const rotulo = itens.find((i) => /^\s*lote\s*:?\s*$/i.test(i.texto));
  if (!rotulo) return null;
  const v = vizinho(rotulo, itens, (i) => /^\s*\d{1,4}\s*$/.test(i.texto));
  return v ? parseInt(v.texto, 10) : null;
}

function achaFase(itens) {
  for (const i of itens) {
    const f = normalizaFase(i.texto);
    if (FASES.some((x) => f === x || (x === 'EM PREG' && f === 'EM PREGÃO'))) return f;
  }
  const aberto = itens.find((i) => /^\s*aberto\s*$/i.test(i.texto));
  return aberto ? 'ABERTO' : '';
}

export function interpretarItens(itens) {
  itens = (itens || []).filter((i) => i && i.texto);
  // valores que pertencem a outros rótulos (incremento, despesas, logística...) não são lance
  const deOutros = new Set(itens.filter((i) => /incr|comiss|despesa|log[ií]stica|taxa|m[ií]nimo/i.test(i.texto))
    .map((r) => vizinho(r, itens, (i) => RX_REAIS.test(i.texto))).filter(Boolean));
  const reais = itens.filter((i) => RX_REAIS.test(i.texto) && !deOutros.has(i));
  // o valor da caixa principal é o R$ de letra maior (o lance em destaque)
  const destaque = [...reais].sort((a, b) => altura(b) - altura(a))[0] || null;
  const temInicial = itens.some((i) => /inicial/i.test(i.texto));
  const rotuloAtual = itens.find((i) => /lance\s*atual/i.test(i.texto));
  const atual = rotuloAtual ? vizinho(rotuloAtual, itens, (i) => RX_REAIS.test(i.texto)) : null;

  let lance = null, inicial = null;
  if (temInicial) {
    const rotuloIni = itens.filter((i) => /inicial/i.test(i.texto)).sort((a, b) => b.y0 - a.y0)[0];
    const v = vizinho(rotuloIni, itens, (i) => RX_REAIS.test(i.texto)) || destaque;
    inicial = v ? valor(v.texto) : null;
  } else {
    lance = (destaque && valor(destaque.texto)) || (atual && valor(atual.texto)) || null;   // R$ 0,00 = sem lance
  }
  const titulo = itens.filter((i) => RX_TITULO.test(i.texto.trim())).sort((a, b) => b.texto.length - a.texto.length)[0];
  const hora = itens.map((i) => i.texto.match(/\b(\d\d:\d\d:\d\d)\b/)).find(Boolean);
  return {
    lote: achaLote(itens),
    lance: lance || null,
    inicial,
    fase: achaFase(itens),
    titulo: titulo ? titulo.texto.trim() : '',
    horaLance: hora ? hora[1] : null,
  };
}
