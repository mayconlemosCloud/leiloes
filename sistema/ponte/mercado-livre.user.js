// ==UserScript==
// @name         Ponte Mercado Livre -> Sistema do leilão
// @namespace    sistema-leilao
// @version      1.0
// @description  Quando a análise completa do sistema abre uma busca de peça no Mercado Livre, lê os anúncios que já estão na tela (título, preço, link), manda para o sistema no seu PC e fecha a aba. Não clica em nada e não faz consultas extras.
// @match        https://lista.mercadolivre.com.br/*
// @grant        GM_xmlhttpRequest
// @grant        window.close
// @connect      localhost
// @connect      127.0.0.1
// @run-at       document-idle
// ==/UserScript==

(function () {
  'use strict';
  // o sistema abre a busca com "#sistema-ml=<token>-<porta>"; sem isso o script não faz nada
  const m = location.hash.match(/sistema-ml=([0-9a-f]+)-(\d+)/);
  if (!m) return;
  const [, token, porta] = m;

  const texto = (el) => (el ? el.textContent.trim() : '');
  function precoDe(card) {
    // o preço de agora (não o riscado "de R$ ...")
    const atual = [...card.querySelectorAll('.andes-money-amount')].find(
      (e) => !e.closest('s') && !e.className.includes('previous') && e.querySelector('.andes-money-amount__fraction')
    );
    if (!atual) return 0;
    const inteiro = texto(atual.querySelector('.andes-money-amount__fraction')).replace(/\D/g, '');
    const centavos = texto(atual.querySelector('.andes-money-amount__cents')).replace(/\D/g, '');
    return Number(inteiro) + (centavos ? Number(centavos) / 100 : 0);
  }
  function ler() {
    let cards = [...document.querySelectorAll('li.ui-search-layout__item, .poly-card, .ui-search-result__wrapper')];
    // um card pode estar dentro do outro: fica só o de fora
    cards = cards.filter((c) => !cards.some((o) => o !== c && o.contains(c)));
    return cards
      .map((c) => {
        const a =
          c.querySelector('a.poly-component__title, .poly-component__title a, a.ui-search-item__group__element, a.ui-search-link') ||
          [...c.querySelectorAll('a[href]')].find((x) => /MLB|produto\.mercadolivre/i.test(x.href));
        return { titulo: texto(a) || texto(c.querySelector('h2, h3')), link: a ? a.href.split('#')[0] : '', preco: precoDe(c) };
      })
      .filter((x) => x.titulo && x.link && x.preco > 0)
      .slice(0, 20);
  }
  function aviso(txt) {
    const d = document.createElement('div');
    d.textContent = txt;
    d.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:99999;background:#16191c;color:#e9ecef;border-radius:10px;padding:10px 14px;font:14px system-ui;box-shadow:0 8px 24px rgba(0,0,0,.4)';
    document.body.appendChild(d);
  }

  let tentativas = 0;
  const vigia = setInterval(() => {
    const anuncios = ler();
    if (!anuncios.length && ++tentativas < 15) return; // espera os anúncios aparecerem (até ~15 s)
    clearInterval(vigia);
    GM_xmlhttpRequest({
      method: 'POST',
      url: `http://127.0.0.1:${porta}/api/relatorios/ponte/mercado-livre`,
      headers: { 'Content-Type': 'application/json' },
      timeout: 8000,
      data: JSON.stringify({ token, anuncios }),
      onload: (r) => {
        if (r.status >= 400) return aviso('Sistema do leilão: ' + (r.responseText || r.status));
        aviso(`Enviado ao sistema: ${anuncios.length} anúncios. Fechando…`);
        setTimeout(() => window.close(), 1500);
      },
      onerror: () => aviso('Não achei o sistema do leilão no PC (ele está ligado?)'),
    });
  }, 1000);
})();
