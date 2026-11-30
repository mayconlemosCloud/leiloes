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
