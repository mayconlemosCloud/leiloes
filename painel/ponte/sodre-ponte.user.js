// ==UserScript==
// @name         Ponte Sodré -> Painel do leilão
// @namespace    painel-leilao
// @version      1.0
// @description  Repassa ao painel (no seu PC) o que o telão da Sodré já recebeu: lote no ar, fase e maior lance. Não faz consultas à Sodré, não dá lance, não clica em nada.
// @match        https://leilao.sodresantoro.com.br/app/telao/*
// @grant        GM_xmlhttpRequest
// @grant        unsafeWindow
// @connect      localhost
// @connect      127.0.0.1
// @run-at       document-start
// ==/UserScript==

(function () {
  'use strict';
  // Endereço do painel no seu PC. Se o painel mudar de porta, troque só este número.
  const PAINEL = 'http://localhost:8767/api/ponte/sodre';

  const pagina = unsafeWindow;
  const leilao = new URLSearchParams(location.search).get('ref');
  let ultimoEnvio = 0, pendente = null;

  // o player da transmissão que o próprio telão mostra (iframe da Red5)
  function videoDoTelao() {
    const f = document.querySelector('iframe[src*="red5"]');
    return f ? f.src : null;
  }

  function enviar(xml) {
    // tira o e-mail/apelido da pessoa antes de sair da página (o painel também descarta)
    xml = xml.replace(/<usuario\b[^>]*?(\/>|>[\s\S]*?<\/usuario>)/gi, '');
    pendente = xml;
    const agora = Date.now();
    if (agora - ultimoEnvio < 900) return;            // no máx. ~1 envio por segundo (e só para o seu PC)
    ultimoEnvio = agora;
    const corpo = JSON.stringify({ leilao, xml: pendente, video: videoDoTelao() });
    pendente = null;
    GM_xmlhttpRequest({ method: 'POST', url: PAINEL, data: corpo, headers: { 'Content-Type': 'application/json' }, timeout: 4000,
                        onerror: () => {}, ontimeout: () => {} });
  }

  // escuta as respostas que a página JÁ recebe (o "ping" do telão). Não cria nenhuma requisição nova à Sodré.
  const XHR = pagina.XMLHttpRequest;
  const abrir = XHR.prototype.open;
  XHR.prototype.open = function (metodo, url) {
    this.__pontePing = /\/telao\/leilao_id\/\d+/.test(String(url));
    return abrir.apply(this, arguments);
  };
  const mandar = XHR.prototype.send;
  XHR.prototype.send = function () {
    if (this.__pontePing) {
      this.addEventListener('load', () => {
        try { if (this.status === 200 && this.responseText) enviar(this.responseText); } catch (e) {}
      });
    }
    return mandar.apply(this, arguments);
  };
})();
