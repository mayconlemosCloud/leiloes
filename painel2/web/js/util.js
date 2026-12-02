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
// opcoes: { leilao: true } procura só anúncios de carro de leilão · { painel: [leilão, lote] } a ponte do Chrome manda o preço de volta
export function linkOlx(titulo, carro, ano, opcoes = {}) {
  const t0 = String(titulo || '').replace(/^(I|IMP)\//i, '');
  const cab = t0.includes('/') ? t0.split('/') : [t0.split(' ')[0], t0.split(' ').slice(1).join(' ')];   // "HYUNDAI TUCSON GLS" (sem barra)
  const marca = (MARCA_OLX[cab[0].toUpperCase()] ?? cab[0]).toLowerCase();
  const modelo = String(carro || cab[1] || '').toLowerCase().replace(/\(.*?\)|\b(aut|mec|flex|tsi|turbo|12v|16v|8v|6v|5p|4p|3p|\d\.\d+)\b\.?/g, ' ')
    .replace(/[^a-z0-9à-ú\- ]/g, ' ').split(/\s+/).filter(Boolean).slice(0, 2).join(' ');
  const a = String(ano || '').split('/').pop();
  const q = [marca, modelo, opcoes.leilao ? '' : a].filter(Boolean).join(' ');   // de leilão: sem ano (o painel usa ±3 anos)
  const volta = opcoes.painel ? `#painel=${opcoes.painel[0]}-${opcoes.painel[1]}-${location.port || 80}` : '';
  return `https://www.olx.com.br/autos-e-pecas/carros-vans-e-utilitarios/estado-rj?q=${encodeURIComponent(q)}${opcoes.leilao ? '&doc=3' : ''}${volta}`;   // doc=3 = filtro "De leilão" da OLX
}

// bloco "Mercado (OLX no RJ)": preço comum x preço dos anúncios de carro de leilão
export function blocoMercado(merc, lid, lote, titulo, carro, ano) {
  const c = (merc || {}).comum, l = (merc || {}).leilao;
  const linha = (rot, x) => x && x.mediana
    ? `<div class="lin"><span>${rot}</span><span><b>${R(x.mediana)}</b> <span class="mut2 xpeq">${x.n} anúncio(s)</span>${urlSegura(x.link) ? ` · <a href="${urlSegura(x.link)}" target="_blank" rel="noopener">exemplo ↗</a>` : ''}</span></div>`
    : `<div class="lin"><span>${rot}</span><span class="mut">${x ? 'nenhum anúncio igual' : 'ainda não buscado'}</span></div>`;
  const anosL = l && /^anos (\d{4}–\d{4})/.exec(l.exemplo || '');
  const desc = c && c.mediana && l && l.mediana ? `<p class="xpeq mut">Carro de leilão anunciado (filtro "De leilão" da OLX${anosL ? ', anos ' + anosL[1] : ''}) ${(d => d >= 0 ? `sai ${d}% mais barato` : `sai ${-d}% mais caro`)(Math.round((1 - l.mediana / c.mediana) * 100))} que o comum${anosL ? ' — anos diferentes, use só como ideia' : ''}.</p>` : '';
  const ia = (merc || {}).ia;
  const estadoIa = ia ? `<p class="xpeq ${ia.estado === 'erro' ? 'erro' : 'mut'}">${ia.estado === 'pesquisando' ? '⏳ ' : ia.estado === 'erro' ? '⚠ ' : '✓ '}${esc(ia.msg)}</p>` : '';
  return `${linha('Anúncios comuns', c)}${linha('Anúncios de carro de leilão', l)}${desc}${estadoIa}
    <div class="card-acoes" style="margin-top:8px">
      <button class="btn btn-pri btn-p" data-preco-ia="${lid}-${lote}" ${ia && ia.estado === 'pesquisando' ? 'disabled' : ''} title="A IA pesquisa anúncios deste carro no RJ (OLX, Webmotors, iCarros…). Leva 1 a 3 min e usa o seu Claude.">Pedir preço à IA</button>
      <a class="btn btn-p btn-olx" href="${esc(linkOlx(titulo, carro, ano, { painel: [lid, lote] }))}" target="_blank" rel="noopener" title="Abre a busca no RJ; a ponte do Chrome manda o preço para cá">Buscar preço na OLX ↗</a>
      <a class="btn btn-p btn-olx" href="${esc(linkOlx(titulo, carro, ano, { leilao: true, painel: [lid, lote] }))}" target="_blank" rel="noopener" title="Busca na OLX com o filtro De leilão (anúncios que o vendedor marcou como carro de leilão)">Buscar os de leilão ↗</a>
    </div>
    <p class="xpeq mut2">"Pedir preço à IA": a IA pesquisa e o preço aparece aqui. Os botões da OLX abrem a busca para você olhar (com a ponte no Tampermonkey, o preço também vem sozinho).</p>`;
}

// clique em "Pedir preço à IA": pede ao painel e vai recarregando até a IA terminar (até ~5 min)
export async function pedirPrecoIA(botao, recarregar) {
  const [lid, lote] = botao.dataset.precoIa.split('-');
  botao.disabled = true; botao.textContent = 'IA pesquisando…';
  const r = await api(`/api/mercado/ia?leilao=${lid}&lote=${lote}`);
  if (r.erro) { toast('⚠ ' + esc(r.erro)); botao.disabled = false; botao.textContent = 'Pedir preço à IA'; return; }
  toast(`A IA está pesquisando o preço do lote ${lote} (1 a 3 min). Pode continuar usando o painel.`);
  let n = 0; const v = setInterval(() => { recarregar(); if (++n >= 60) clearInterval(v); }, 5000);
}
