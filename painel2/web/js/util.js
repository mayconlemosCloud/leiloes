// Utilidades comuns às páginas (sem dependências).
export const $ = s => document.querySelector(s);
export const $$ = s => [...document.querySelectorAll(s)];
export const R = v => v == null || isNaN(v) ? '—' : 'R$ ' + Math.round(v).toLocaleString('pt-BR');
export const K = v => v == null || isNaN(v) ? '—' : (Math.round(v / 100) / 10).toLocaleString('pt-BR') + ' mil';
export const pct = v => v == null || isNaN(v) ? '—' : Math.round(v * 100) + '%';
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
export const urlSegura = u => /^https?:\/\//i.test(u || '') ? esc(u) : '';
export const hhmmss = ts => new Date(ts * 1000).toLocaleTimeString('pt-BR');
export const maiuscula = s => s ? s.charAt(0).toUpperCase() + s.slice(1) : s;

export async function api(caminho, opcoes) {
  const r = await fetch(caminho, Object.assign({ cache: 'no-store' }, opcoes));
  return r.json();
}

export function toast(html, ms = 7000) {
  let box = $('#toasts');
  if (!box) { box = document.createElement('div'); box.id = 'toasts'; box.className = 'toasts'; document.body.appendChild(box); }
  const t = document.createElement('div'); t.className = 'toast'; t.innerHTML = html; box.prepend(t);
  setTimeout(() => t.remove(), ms);
}

// só redesenha um bloco quando o HTML mudou (evita piscar e perder foco)
const memo = {};
export function pintar(sel, html) {
  if (memo[sel] === html) return false;
  memo[sel] = html; const el = $(sel); if (el) el.innerHTML = html; return true;
}
export function esquecer() { for (const k in memo) delete memo[k]; }

// localStorage nunca pode quebrar a página (janela privada, bloqueio)
export const guardado = {
  ler(k, padrao = null) { try { const v = localStorage.getItem(k); return v == null ? padrao : JSON.parse(v); } catch (e) { return padrao; } },
  gravar(k, v) { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} },
};

// busca na OLX (anúncios no RJ) do mesmo modelo e ano, para comparar o preço de mercado
const MARCA_OLX = { VW: 'volkswagen', CHEV: 'chevrolet', GM: 'chevrolet', 'M.BENZ': 'mercedes-benz', LR: 'land rover', MMC: 'mitsubishi', CAOACHERY: 'caoa chery', I: '' };
export function linkOlx(titulo, carro, ano) {
  const cab = String(titulo || '').replace(/^(I|IMP)\//i, '').split('/');
  const marca = (MARCA_OLX[cab[0].toUpperCase()] ?? cab[0]).toLowerCase();
  const modelo = String(carro || cab[1] || '').toLowerCase().replace(/\(.*?\)|\b(aut|mec|flex|tsi|turbo|12v|16v|8v|6v|5p|4p|3p|\d\.\d+)\b\.?/g, ' ')
    .replace(/[^a-z0-9à-ú\- ]/g, ' ').split(/\s+/).filter(Boolean).slice(0, 2).join(' ');
  const a = String(ano || '').split('/').pop();
  const q = [marca, modelo, a].filter(Boolean).join(' ');
  return `https://www.olx.com.br/autos-e-pecas/carros-vans-e-utilitarios/estado-rj?q=${encodeURIComponent(q)}`;
}
