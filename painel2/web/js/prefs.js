// Preferências da pessoa (ficam no navegador): sessão do vídeo, favoritos, limites próprios, som.
// As chaves antigas do painel (fav:, lim:, limPct:, som) continuam valendo.
import { guardado } from './util.js';

const cru = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
const gravarCru = (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, String(v)); } catch (e) {} };

// ---------- sessão: qual vídeo e qual leilão o painel está seguindo, e o ponto da gravação ----------
export const sessao = {
  ler: () => guardado.ler('sessao'),
  gravar: s => guardado.gravar('sessao', s),
  ponto(t) { const s = guardado.ler('sessao'); if (s) { s.t = t; s.quando = Date.now(); guardado.gravar('sessao', s); } },
  limpar: () => guardado.gravar('sessao', null),
};

export function prefsDo(lid) {
  const favs = () => new Set(JSON.parse(cru('fav:' + lid) || '[]'));
  return {
    favs,
    alternarFav(n) { const f = favs(); f.has(n) ? f.delete(n) : f.add(n); gravarCru('fav:' + lid, JSON.stringify([...f])); },
    meu: n => { const v = cru(`lim:${lid}:${n}`); return v ? +v : null; },
    pctLote: n => { const v = cru(`limPctLote:${lid}:${n}`); return v ? +v : null; },
    get pctGeral() { const v = cru('limPct:' + lid); return v ? +v : null; },
    salvarLimite(n, valor, pctUsado) { gravarCru(`lim:${lid}:${n}`, Math.round(valor)); gravarCru(`limPctLote:${lid}:${n}`, pctUsado); },
    salvarPctGeral(p) { gravarCru('limPct:' + lid, p); },
    limparLimite(n, geral) { gravarCru(`lim:${lid}:${n}`, null); gravarCru(`limPctLote:${lid}:${n}`, null); if (geral) gravarCru('limPct:' + lid, null); },
  };
}

export const som = {
  ligado: () => cru('som') !== '0',
  alternar() { gravarCru('som', som.ligado() ? '0' : '1'); return som.ligado(); },
};
export const fala = {
  aberta: () => cru('fala') === '1',
  alternar() { gravarCru('fala', fala.aberta() ? '0' : '1'); return fala.aberta(); },
};
