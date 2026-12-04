// Tela ao vivo: entrada (link + leilão) -> painel (card do lote, vídeo, próximos).
// Tudo roda aqui no navegador: o vídeo é o player do YouTube; a leitura é uma captura só do quadro do player.
import { criarLeitorPaddle } from './ocr_paddle.js';
import { idDoYoutube, linkDoPlayer } from '../comum/youtube.js';
import { INTERVALO_MS, aplicarLeitura, brl, decidir, lerItens, montarCard, novoEstado, proximos } from './acompanhar.js';

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const K = (v) => v == null ? '—' : v >= 1000 ? `${Math.round(v / 1000)} mil` : brl(v);
const guardar = (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch {} };
const lido = (k) => { try { return localStorage.getItem(k); } catch { return null; } };

let leiloes = [], escolhido = null, catalogo = null, lotes = {}, titulos = {}, leitor = null, carregando = null;
let estado = novoEstado(), timer = null, ocupado = false, fluxo = null, fonte = null, ultimoLance = null, lidoEm = 0;

// ---------- preferências (ficam só neste navegador) ----------
const chave = () => catalogo ? `${catalogo.leilao.leiloeiro}/${catalogo.leilao.codigo}` : '';
const favs = () => new Set(JSON.parse(lido('fav:' + chave()) || '[]'));
function alternarFav(n) { const f = favs(); f.has(n) ? f.delete(n) : f.add(n); guardar('fav:' + chave(), JSON.stringify([...f])); desenhar(); }
const margem = () => { const v = parseFloat($('margem').value); return v > 0 && v < 100 ? v / 100 : null; };
$('margem').value = lido('margem') || '';
$('margem').onchange = () => { guardar('margem', $('margem').value); desenhar(); };

function status(t) { $('status').textContent = t; }

// ---------- entrada ----------
async function carregarLeiloes() {
  ({ leiloes } = await (await fetch('/api/leiloes/')).json());
  $('lista').innerHTML = leiloes.length ? leiloes.map((l, i) => `<label class="escolha" data-i="${i}">
      <input type="radio" name="leilao"><span><span class="nome">${esc(l.nome)}</span><br><span class="xpeq mut">${esc(l.leiloeiro)} · código ${esc(l.codigo)}</span></span>
      <span class="dir xpeq mut">${l.data ? new Date(l.data).toLocaleDateString('pt-BR', { timeZone: 'America/Sao_Paulo' }) : ''}</span></label>`).join('')
    : '<p class="mut">Nenhum leilão importado ainda.</p>';
  for (const el of $('lista').querySelectorAll('.escolha')) {
    el.onclick = () => {
      for (const o of $('lista').querySelectorAll('.escolha')) o.classList.toggle('on', o === el);
      escolhido = leiloes[+el.dataset.i]; el.querySelector('input').checked = true; podeAbrir();
    };
  }
}
const podeAbrir = () => { $('ok').disabled = !escolhido || (!idDoYoutube($('link').value) && !$('teste')?.checked); };
$('link').oninput = podeAbrir;
if ($('teste')) $('teste').onchange = podeAbrir;
$('form').onsubmit = (e) => { e.preventDefault(); abrir(); };
$('ok').onclick = abrir;
$('trocar').onclick = () => { parar(); $('painel').hidden = true; $('entrada').hidden = false; $('trocar').hidden = true; };

async function abrir() {
  if (!escolhido) return;
  await escolher(`${escolhido.leiloeiro}/${escolhido.codigo}`);
  const teste = $('teste')?.checked;
  if (!teste) {
    guardar('link', $('link').value);
    $('player').innerHTML = `<iframe src="${linkDoPlayer($('link').value)}" allow="autoplay; fullscreen; encrypted-media" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen title="Live"></iframe>`;
  } else {
    $('player').innerHTML = '<video src="/teste/video.mp4" muted loop playsinline controls></video>';
  }
  $('ler').textContent = teste ? 'Ler o vídeo de teste' : 'Ler a live';
  $('ler').dataset.origem = teste ? 'teste' : 'aba';
  $('entrada').hidden = true; $('painel').hidden = false; $('trocar').hidden = false;
}

async function escolher(v) {
  catalogo = await (await fetch(`/api/leiloes/${v}/`)).json();
  lotes = Object.fromEntries(catalogo.lotes.map((l) => [l.numero, l]));
  titulos = Object.fromEntries(catalogo.lotes.map((l) => [l.numero, l.titulo]));
  estado = novoEstado();
  $('nomeLeilao').textContent = catalogo.leilao.nome;
  status(`${catalogo.lotes.length} lotes carregados`);
  prepararLeitor();
  desenhar();
  return $('status').textContent;
}

// a IA de leitura (~30 MB) baixa uma vez e fica no cache do navegador
function prepararLeitor() {
  carregando ||= criarLeitorPaddle().then((l) => (leitor = l));
  return carregando;
}

// ---------- leitura ----------
async function comecar(origem) {
  parar();
  if (origem === 'aba') {
    if (!$('player').querySelector('iframe')) throw new Error('abra a live primeiro');
    // "esta guia" + recorte exato no player: o vídeo que a pessoa vê continua sendo o player do YouTube, liso
    fluxo = await navigator.mediaDevices.getDisplayMedia({
      video: { frameRate: { ideal: 2, max: 5 } }, audio: false, preferCurrentTab: true, selfBrowserSurface: 'include' });
    const [faixa] = fluxo.getVideoTracks();
    faixa.onended = parar;
    if (!('CropTarget' in window) || !faixa.cropTo) { parar(); throw new Error('este navegador não recorta a guia: use o Chrome ou o Edge do computador'); }
    if (faixa.getSettings().displaySurface !== 'browser') { parar(); throw new Error('escolha "Esta guia" (a própria guia do painel)'); }
    await faixa.cropTo(await CropTarget.fromElement($('player')));
    fonte = $('video');
    fonte.srcObject = fluxo;
  } else {
    if (!$('player').querySelector('video')) $('player').innerHTML = '<video src="/teste/video.mp4" muted loop playsinline controls></video>';
    fonte = $('player').querySelector('video');
  }
  await fonte.play();
  if (!leitor) { status('Carregando a IA de leitura…'); await prepararLeitor(); }
  $('parar').disabled = false; $('ler').disabled = true;
  status('Lendo…');
  timer = setInterval(passo, INTERVALO_MS);
  passo();
}

async function passo() {
  if (ocupado || !leitor || !fonte || !fonte.videoWidth) return;
  ocupado = true;
  try {
    const t0 = performance.now();
    const r = lerItens(await leitor.itens(fonte), titulos);
    estado = aplicarLeitura(estado, r);
    lidoEm = Date.now();
    status(`Lido às ${new Date().toLocaleTimeString('pt-BR')} em ${Math.round(performance.now() - t0)} ms (${leitor.motor === 'webgpu' ? 'placa de vídeo' : 'processador'})` +
           (estado.manual ? ' · lote à mão' : ''));
    window.ultimaLeitura = r;
    desenhar();
  } catch (e) {
    status('Erro na leitura: ' + e.message);
  } finally {
    ocupado = false;
  }
}

function parar() {
  clearInterval(timer); timer = null;
  if (fluxo) { fluxo.getTracks().forEach((t) => t.stop()); fluxo = null; }
  $('video').srcObject = null;
  fonte = null;
  $('parar').disabled = true; $('ler').disabled = false;
  if (catalogo) status('Parado');
}

// ---------- desenho ----------
function desenhar() {
  const c = montarCard(estado, lotes, margem());
  window.cardAtual = c;
  $('card').innerHTML = card(c);
  $('prox').innerHTML = listaProximos(c.lote);
  $('m-auto').hidden = !(c.manual || c.lanceManual);
  const box = $('lanceBox');
  if (box && c.lance != null && ultimoLance != null && c.lance > ultimoLance) box.classList.add('subiu');
  ultimoLance = c.lance ?? null;
  document.title = c.lote != null && !c.desconhecido ? `${c.lote} · ${brl(c.lance ?? c.inicial)} · Leilão` : 'Leilão ao vivo';
}

function card(c) {
  if (c.lote == null || c.desconhecido) {
    return `<div class="card cartao vazio"><div>${c.desconhecido ? `Lote ${c.lote} não está no catálogo deste leilão.` : fluxo || timer ? '<div class="lendo" style="text-align:left"><b>Lendo a tela do vídeo…</b></div>' : 'Clique em <b>Ler a live</b> embaixo do vídeo.'}
      <p class="peq mut2">O card aparece assim que o número do lote estiver na tela. Se precisar, digite o lote à mão abaixo.</p></div></div>`;
  }
  const d = decidir(c), valor = c.lance ?? c.inicial, fav = favs().has(c.lote);
  const semLeitura = timer && lidoEm && Date.now() - lidoEm > 10000;
  const fase = /DOU-LHE|HOMOLOG|CONDICIONAL/.test(c.fase || '') ? c.fase : '';
  const rotulo = c.lance != null ? (c.manual ? 'Lance (digitado)' : 'Lance agora') : c.inicial != null ? 'Lance inicial · ninguém deu lance ainda' : 'Lance';
  return `<div class="card cartao">
    ${semLeitura ? `<div class="lendo"><b>Sem leitura nova</b> desde ${new Date(lidoEm).toLocaleTimeString('pt-BR')}: confira o lance no vídeo.</div>` : ''}
    <div class="card-topo">
      <span class="lote">LOTE ${c.lote}${c.manual ? ' (à mão)' : ''}</span>
      <button class="estrela ${fav ? 'on' : ''}" data-fav="${c.lote}" title="${fav ? 'Tirar dos meus carros' : 'Marcar como meu carro'}">${fav ? '★' : '☆'}</button>
      ${fase ? `<span class="fase">${esc(fase)}</span>` : ''}
      <span class="dir">${c.link ? `<a class="btn btn-p" href="${esc(c.link)}" target="_blank" rel="noopener">Dar lance no site ↗</a>` : ''}</span>
    </div>
    <h2>${esc(c.titulo)} <small>${esc(c.ano || '')}</small></h2>
    <div class="heroi">
      <div class="lance" id="lanceBox"><small>${rotulo}</small><b>${brl(valor)}</b><span class="fonte">${c.manual || c.lanceManual ? 'digitado' : 'lido na tela do vídeo'}</span></div>
      <div class="decisao k-${d.k}"><div class="palavra">${esc(d.t)}</div><div class="motivo">${esc(d.s)}</div></div>
    </div>
    ${regua(valor, c.limitePessoal, d.k)}
    ${c.limitePessoal ? `<div class="faixa-txt"><span>ótimo até <b>${K(c.limitePessoal * 0.70)}</b></span><span>bom até <b>${K(c.limitePessoal * 0.85)}</b></span><span>máximo <b>${K(c.limitePessoal)}</b></span>${margem() ? `<span>sua margem ${Math.round(margem() * 100)}%</span>` : ''}</div>` : ''}
    <div class="contas">
      <div class="cartao-2 valor destaque"><small>Se ganhar agora, paga</small><b>${brl(c.totalPago ?? c.totalPeloInicial)}</b><span>lance + 5% + taxa ${brl(c.taxa)}</span></div>
      <div class="cartao-2 valor"><small>No limite, paga no máximo</small><b>${c.limitePessoal ? brl(c.limitePessoal * 1.05 + (c.taxa || 0)) : '—'}</b><span>${c.limitePessoal ? `limite ${brl(c.limitePessoal)}` : 'sem limite calculado'}</span></div>
      <div class="cartao-2 valor"><small>Tabela FIPE</small><b>${brl(c.fipe)}</b><span title="${esc(c.fipe_modelo)}">${c.fipe_incerta ? 'versão incerta · ' : ''}${esc(c.fipe_modelo || (c.fipe ? '' : 'sem FIPE'))}</span></div>
    </div>
    ${(c.avisos || []).length ? `<ul class="atencao">${c.avisos.map((a) => `<li>${esc(a)}</li>`).join('')}</ul>` : ''}
  </div>`;
}

// régua: onde está o valor em relação a ótimo / bom / apertado / passou (as únicas cores fortes, sempre com o nome)
function regua(valor, lim, k) {
  if (!lim) return '';
  const fim = Math.max(lim * 1.2, (valor || 0) * 1.06), p = (v) => Math.max(0, Math.min(100, v / fim * 100));
  const zona = (de, ate, cor) => `<div class="z" style="left:${p(de)}%;width:${p(ate) - p(de)}%;background:${cor}"></div>`;
  const rot = (de, ate, txt) => p(ate) - p(de) > 11 ? `<div class="rot" style="left:${(p(de) + p(ate)) / 2}%">${txt}</div>` : '';
  const cor = { vale: 'var(--otimo)', bom: 'var(--bom)', limite: 'var(--apertado)', nao: 'var(--passou)' }[k];
  return `<div class="regua"><div class="trilho">${zona(0, lim * .7, 'var(--otimo)')}${zona(lim * .7, lim * .85, 'var(--bom)')}${zona(lim * .85, lim, 'var(--apertado)')}${zona(lim, fim, 'var(--passou)')}</div>
    ${rot(0, lim * .7, 'ÓTIMO')}${rot(lim * .7, lim * .85, 'BOM')}${rot(lim * .85, lim, 'APERTADO')}${rot(lim, fim, 'PASSOU')}
    ${valor != null ? `<div class="ptr" style="left:${p(valor)}%"><span ${cor ? `style="background:${cor};color:${k === 'nao' ? '#fff' : '#0b0d0f'}"` : ''}>${K(valor)}</span><i></i></div>` : ''}</div>`;
}

function listaProximos(atual) {
  const fv = favs(), lista = proximos(lotes, atual, fv, margem());
  if (!lista.length) return '<div class="peq mut2" style="padding:6px 0">Nenhum carro bom pela frente (pelo lance inicial).</div>';
  return lista.map((l) => {
    const d = decidir({ ...l, lance: l.lance_inicial });
    return `<div class="prox-item"><span class="n">${fv.has(l.numero) ? '★' : ''}${l.numero}</span>
      <span class="nome">${esc(l.titulo)} <span class="mut2">${esc((l.ano || '').slice(-4))}</span></span>
      <span class="marca-status k-${d.k}">${{ vale: 'ótimo', bom: 'bom', limite: 'apertado' }[d.k] || ''}</span>
      <span class="lim">inicial ${K(l.lance_inicial)} · até ${K(l.limitePessoal)}</span></div>`;
  }).join('');
}

// ---------- botões ----------
$('card').onclick = (e) => { const b = e.target.closest('[data-fav]'); if (b) alternarFav(+b.dataset.fav); };
$('m-form').onsubmit = (e) => {
  e.preventDefault();
  const n = parseInt($('m-lote').value, 10), lance = parseFloat($('m-lance').value);
  if (n) estado = { ...estado, lote: n, manual: true, candidato: null, lance: null, inicial: null, fase: null };
  estado = { ...estado, lanceManual: lance > 0 ? lance : null };
  desenhar();
};
$('m-auto').onclick = () => { estado = { ...estado, manual: false, lanceManual: null }; $('m-lote').value = $('m-lance').value = ''; desenhar(); };
$('ler').onclick = () => comecar($('ler').dataset.origem || 'aba').catch((e) => status('Não deu para ler: ' + e.message));
$('parar').onclick = parar;
setInterval(() => { if (timer) desenhar(); }, 5000);      // aviso de "sem leitura nova"

$('link').value = lido('link') || '';
await carregarLeiloes();
podeAbrir();
desenhar();
window.aoVivo = { comecar, parar, escolher, abrir };
