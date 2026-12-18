// Entrada da página: com um vídeo já escolhido (link ?video=&leilao= ou o último guardado) vai direto ao painel;
// senão abre o assistente. "Trocar vídeo" volta ao assistente.
import { sessao } from './prefs.js';
import { abrirAssistente } from './assistente.js';
import { abrirPainel } from './painel.js';

function assistente() { sessao.limpar(); history.replaceState(null, '', '/'); abrirAssistente(s => abrirPainel(s, assistente)); }

const q = new URLSearchParams(location.search), salvo = sessao.ler();
if (q.has('inicio')) {
  const link = q.get('inicio');
  assistente();
  if (link) {
    document.querySelector('#w1link').value = link;
    document.querySelector('#w1form').requestSubmit();
  }
} else if (q.get('site') === '1' && q.get('leilao')) {
  abrirPainel(salvo && String(salvo.leilao) === q.get('leilao') ? salvo : { leilao: +q.get('leilao'), fonte: 'site', ao_vivo: true }, assistente);
} else if (q.get('video') && q.get('leilao')) {
  const mesmo = salvo && salvo.video === q.get('video') && String(salvo.leilao) === q.get('leilao');
  abrirPainel(mesmo ? salvo : { video: q.get('video'), leilao: +q.get('leilao'), ao_vivo: q.get('vivo') === '1', t: 0 }, assistente);
} else if (salvo && salvo.leilao && (salvo.video || salvo.fonte === 'site')) abrirPainel(salvo, assistente);
else assistente();
