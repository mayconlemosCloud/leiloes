// ==UserScript==
// @name         Ponte OLX -> Painel do leilão
// @namespace    painel-leilao
// @version      1.0
// @description  Quando a busca da OLX é aberta pelo botão "Buscar preço na OLX" do painel, lê os anúncios que já estão na tela e manda preço/km/título para o painel no seu PC. Não faz consultas extras, não clica em nada.
// @match        https://www.olx.com.br/*
// @grant        GM_xmlhttpRequest
// @connect      localhost
// @connect      127.0.0.1
// @run-at       document-idle
// ==/UserScript==

(function () {
  'use strict';
  // o painel abre a busca com "#painel=<leilão>-<lote>-<porta>"; sem isso o script não faz nada
  const m = location.hash.match(/painel=(\d+)-(\d+)-(\d+)/);
  if (!m) return;
  const [, leilao, lote, porta] = m;

  function ler() {
    return [...document.querySelectorAll('section.olx-adcard')].map(c => {
      const a = c.querySelector('a.olx-adcard__link');
      const rotulos = [...c.querySelectorAll('[aria-label]')].map(e => e.getAttribute('aria-label') || '');
      const preco = (c.textContent.match(/R\$\s?([\d.]+)/) || [, '0'])[1].replace(/\./g, '');
      const km = (rotulos.find(t => /quil[ôo]metros/i.test(t)) || '').replace(/\D/g, '');
      return { titulo: a ? a.title : '', link: a ? a.href : '', preco: +preco, km: +km || null, detalhes: rotulos.join(' · ') };
    }).filter(x => x.titulo && x.preco);
  }

  function aviso(txt) {
    const d = document.createElement('div');
    d.textContent = txt;
    d.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:99999;background:#16191c;color:#e9ecef;border:1px solid #3a4148;border-radius:10px;padding:10px 14px;font:14px system-ui;box-shadow:0 8px 24px rgba(0,0,0,.4)';
    document.body.appendChild(d);
    setTimeout(() => d.remove(), 8000);
  }

  let tentativas = 0;
  const vigia = setInterval(() => {
    const anuncios = ler();
    if (!anuncios.length && ++tentativas < 15) return;          // espera os anúncios aparecerem (até ~15 s)
    clearInterval(vigia);
    GM_xmlhttpRequest({
      method: 'POST', url: `http://localhost:${porta}/api/ponte/olx`, headers: { 'Content-Type': 'application/json' }, timeout: 8000,
      data: JSON.stringify({ leilao, lote, busca: location.href.split('#')[0], anuncios }),
      onload: r => {
        try {
          const d = JSON.parse(r.responseText);
          if (d.erro) return aviso('Painel: ' + d.erro);
          const f = v => 'R$ ' + Math.round(v).toLocaleString('pt-BR');
          aviso(`Enviado ao painel (lote ${lote}): ${d.lidos} anúncios lidos` + (d.comum ? ` · mediana ${f(d.comum.olx_mediana)} (${d.comum.olx_n})` : ' · nenhum do mesmo modelo/ano')
                + (d.leilao ? ` · de leilão ${f(d.leilao.olx_mediana)} (${d.leilao.olx_n})` : ''));
        } catch (e) { aviso('Painel respondeu algo inesperado'); }
      },
      onerror: () => aviso('Não achei o painel no PC (ele está ligado?)'),
    });
  }, 1000);
})();
