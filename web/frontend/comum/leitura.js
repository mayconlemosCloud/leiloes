// O que está escrito NA TELA do vídeo do leilão: regras puras sobre o texto do OCR.
// Mesma lógica de painel/app/dominio/tela.py (o vídeo manda; nunca chuta o lote).

export const FASES = ['DOU-LHE UMA', 'DOU-LHE DUAS', 'HOMOLOGANDO', 'VENDIDO', 'CONDICIONAL', 'SEM LICITANTE', 'REPASSE', 'RETIRADO', 'EM PREG'];

// "R$ 39.000,00" -> 39000 (o OCR às vezes lê "R$" como "RS" ou "R5"). Pega o último valor do texto.
export function valor(txt) {
  const achados = [...(txt || '').matchAll(/R\s?[$S5]\s?([\d.]+,\d\d)/g)];
  if (!achados.length) return null;
  return parseFloat(achados[achados.length - 1][1].replace(/\./g, '').replace(',', '.'));
}

export function normalizaFase(f) {
  f = (f || '').replace(/\s+/g, ' ').trim().toUpperCase();
  f = f.replace(/DOU\s*-?\s*LHE\s*/g, 'DOU-LHE ');
  for (const chave of FASES) {
    if (f.includes(chave)) return chave === 'EM PREG' ? 'EM PREGÃO' : chave;
  }
  return f;
}

// textos das regiões -> {lote, lance, inicial, fase, titulo, horaLance}
export function interpretar(t) {
  const topo = t.topo || '';
  // "Lote: 040" na mesma linha, ou rótulos numa linha e valores na de baixo ("040 R$ 0,00 ...")
  const m = topo.match(/lote\D{0,6}(\d{3})/i) || topo.match(/^\D{0,8}(\d{3})\b/) || topo.match(/^\s*(\d{3})\b/m);
  const lote = m ? parseInt(m[1], 10) : null;
  const caixa = t.caixa || '';
  let inicial = null;
  let lance;
  if (/inicial/i.test(caixa)) {          // "Confirme o Lance Inicial R$ 39.000": ninguém deu lance ainda
    inicial = valor(caixa);
    lance = null;
  } else {
    lance = valor(caixa) || valor(topo.split(/Incr/)[0]) || null;   // "Lance Atual R$ 0,00" = sem lance
  }
  const hora = caixa.match(/(\d\d:\d\d:\d\d)/);
  return { lote: lote || null, lance, inicial, fase: normalizaFase(t.fase), titulo: (t.titulo || '').trim(), horaLance: hora ? hora[1] : null };
}

function limpa(s) {
  s = (s || '').toUpperCase().split(',')[0];
  return s.replace(/O/g, '0').replace(/I/g, '1').replace(/[^A-Z0-9]/g, '');
}

// mesma nota do difflib.SequenceMatcher(None, a, b).ratio() do Python (Ratcliff/Obershelp, sem "junk")
export function semelhanca(a, b) {
  const blocos = (a0, a1, b0, b1) => {
    let melhor = [a0, b0, 0];
    for (let i = a0; i < a1; i++) {
      for (let j = b0; j < b1; j++) {
        let k = 0;
        while (i + k < a1 && j + k < b1 && a[i + k] === b[j + k]) k++;
        if (k > melhor[2]) melhor = [i, j, k];
      }
    }
    if (!melhor[2]) return 0;
    const [i, j, k] = melhor;
    return k + blocos(a0, i, b0, j) + blocos(i + k, a1, j + k, b1);
  };
  const total = a.length + b.length;
  return total ? (2 * blocos(0, a.length, 0, b.length)) / total : 1;
}

// carro escrito na tela -> nº do lote (só se o nome bater bem com UM lote)
export function lotePeloTitulo(titulo, titulos) {
  const alvo = limpa(titulo);
  if (alvo.length < 6) return null;
  const notas = Object.entries(titulos)
    .map(([n, t]) => [semelhanca(alvo, limpa(t)), parseInt(n, 10)])
    .sort((x, y) => y[0] - x[0] || y[1] - x[1]);
  if (notas.length && notas[0][0] >= 0.8 && (notas.length === 1 || notas[0][0] - notas[1][0] >= 0.06)) return notas[0][1];
  return null;
}

// o número lido precisa existir no leilão; sem número, tenta pelo nome do carro. Nunca chuta.
export function conferir(res, titulos) {
  if (res.erro || !titulos || !Object.keys(titulos).length) return res;
  if (!(String(res.lote) in titulos)) {
    res.loteLido = res.lote;
    res.lote = lotePeloTitulo(res.titulo, titulos);
    if (res.lote) res.peloTitulo = true;
  }
  return res;
}
