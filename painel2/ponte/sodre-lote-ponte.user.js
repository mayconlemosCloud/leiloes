// ==UserScript==
// @name         Ponte Sodré (página do lote) -> Painel do leilão
// @namespace    painel-leilao
// @version      1.0
// @description  Quando o painel abre a página de um lote (botão "Refazer" da análise profunda), lê o que a página já mostra (descrição, dados, fotos) e manda para o painel no seu PC. Não dá lance, não clica em nada. Sem o "#painel=" no endereço, não faz nada.
// @match        https://leilao.sodresantoro.com.br/leilao/*/lote/*
// @grant        GM_xmlhttpRequest
// @connect      localhost
// @connect      127.0.0.1
// @connect      *
// @run-at       document-idle
// ==/UserScript==

(function () {
  'use strict';
  // o painel abre a página com "#painel=<leilão>-<lote>-<porta>"; sem isso o script não faz nada
  const m = location.hash.match(/painel=(\d+)-(\d+)-(\d+)/);
  if (!m) return;
  const [, leilao, lote, porta] = m;
  const PAINEL = `http://localhost:${porta}/api/ponte/sodre_lote?leilao=${leilao}&lote=${lote}`;
  const MAX_FOTOS = 15;

  const caixa = document.createElement('div');
  caixa.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:99999;background:#16191c;color:#e9ecef;border:1px solid #3a4148;border-radius:10px;padding:10px 14px;font:14px system-ui;box-shadow:0 8px 24px rgba(0,0,0,.4);max-width:360px';
  const aviso = txt => { caixa.textContent = 'Painel do leilão: ' + txt; if (!caixa.isConnected) document.body.appendChild(caixa); };
  const espera = ms => new Promise(r => setTimeout(r, ms));

  function req(opts) {
    return new Promise((ok, falha) => GM_xmlhttpRequest(Object.assign({ timeout: 30000, onload: ok, onerror: falha, ontimeout: falha }, opts)));
  }
  const painel = (fase, data, tipo) => req({ method: 'POST', url: `${PAINEL}&fase=${fase}`, data, headers: { 'Content-Type': tipo } });

  // texto da página: descrição, condições do lote e "Dados" (combustível, km, cor...). Sem a lista de lotes do seletor e sem e-mail.
  function texto() {
    return document.body.innerText.split('\n')
      .map(l => l.trim()).filter(l => l && !/^Leil[ãa]o:\s*\d+\s*-\s*Lote:/i.test(l))
      .join('\n').replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, '[e-mail]').slice(0, 20000);
  }

  // endereços das fotos do lote que a página já tem (img, links de ampliar, lazy-load, fundo de css)
  function enderecos() {
    const urls = [];
    const add = u => { if (!u) return; try { u = new URL(u, location.href).href; } catch (e) { return; }
      if (!/^https?:/.test(u) || /\.(svg|gif)(\?|$)/i.test(u) || /logo|icon|sprite|banner|avatar|whatsapp|facebook|google|doubleclick|clarity|selo|bandeira/i.test(u)) return;
      if (!urls.includes(u)) urls.push(u); };
    document.querySelectorAll('a[href]').forEach(a => { if (/\.(jpe?g|png|webp)(\?|$)/i.test(a.href)) add(a.href); });
    document.querySelectorAll('[data-zoom-image],[data-large],[data-full],[data-image],[data-src],[data-lazy]').forEach(e =>
      ['data-zoom-image', 'data-large', 'data-full', 'data-image', 'data-src', 'data-lazy'].forEach(k => add(e.getAttribute(k))));
    document.querySelectorAll('img').forEach(i => {
      const ss = (i.getAttribute('srcset') || '').split(',').map(x => x.trim().split(' ')[0]).filter(Boolean);
      if (ss.length) add(ss[ss.length - 1]);
      if (!i.complete || i.naturalWidth >= 300 || !i.naturalWidth) add(i.currentSrc || i.src);
    });
    document.querySelectorAll('[style*="background-image"]').forEach(e => { const r = (e.style.backgroundImage || '').match(/url\(["']?(.*?)["']?\)/); if (r) add(r[1]); });
    return urls;
  }

  const ehFoto = b => (b[0] === 0xFF && b[1] === 0xD8) || (b[0] === 0x89 && b[1] === 0x50) || (b[0] === 0x52 && b[1] === 0x49 && b[8] === 0x57);

  async function rodar() {
    aviso('lendo a página do lote…');
    for (let i = 0; i < 40 && !/Combust[ií]vel/i.test(document.body.innerText); i++) await espera(500);   // espera os "Dados" aparecerem
    await espera(1500);                                                                                     // fotos carregarem
    await painel('ficha', JSON.stringify({ texto: texto() }), 'application/json');
    const urls = enderecos();
    let enviadas = 0; const vistos = new Set();
    for (const u of urls) {
      if (enviadas >= MAX_FOTOS) break;
      aviso(`mandando fotos para o painel (${enviadas})…`);
      try {
        const r = await req({ method: 'GET', url: u, responseType: 'arraybuffer' });
        const buf = r.response; if (!buf || buf.byteLength < 25000 || buf.byteLength > 8e6) continue;   // < 25 KB = miniatura/ícone
        const b = new Uint8Array(buf); if (!ehFoto(b)) continue;
        const chave = buf.byteLength + ':' + b.slice(200, 232).join(','); if (vistos.has(chave)) continue; vistos.add(chave);
        const s = await painel('foto', new Blob([buf]), 'application/octet-stream');
        if (s.status === 200) enviadas++;
      } catch (e) { /* uma foto que falha não para as outras */ }
    }
    await painel('pronto', '{}', 'application/json');
    aviso(`pronto: dados e ${enviadas} foto(s) enviados. A IA começou no painel. Esta aba fecha sozinha.`);
    await espera(4000);
    window.close();
  }

  rodar().catch(e => aviso('não consegui falar com o painel (ele está ligado na porta ' + porta + '?). ' + (e && e.message || '')));
})();
