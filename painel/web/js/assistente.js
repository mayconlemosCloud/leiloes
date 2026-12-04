// ASSISTENTE DE ENTRADA: 1) link do vídeo  2) de qual leilão é  3) abre o painel. Nada de vídeo/painel antes disso.
import { $, api, esc } from './util.js';

let video = null, escolhido = null, aoAbrir = null;

const dur = s => s ? `${Math.floor(s / 3600)}h${String(Math.floor(s % 3600 / 60)).padStart(2, '0')}` : '';
const dataBR = d => d ? d.split('-').reverse().slice(0, 2).join('/') : '';

function etapa(n) {
  $('#w1').hidden = n !== 1; $('#w2').hidden = n !== 2;
  $('#et1').className = n === 1 ? 'on' : 'feito'; $('#et2').className = n === 2 ? 'on' : '';
  if (n === 1) setTimeout(() => $('#w1link').focus(), 0);
}

async function conferir(caminho) {
  $('#w1msg').innerHTML = '<span class="mut">Conferindo o vídeo…</span>'; $('#w1ok').disabled = true;
  let v;
  try { v = await api(caminho); } catch (e) { v = { erro: 'sem conexão com o servidor do painel' }; }
  $('#w1ok').disabled = false;
  if (v.erro) { $('#w1msg').innerHTML = `<span class="erro">${esc(v.erro)}</span>`; return; }
  $('#w1msg').textContent = '';
  video = v; v.tipo === 'leilao' ? mostrarLeilaoDoSite() : mostrarLeiloes(); etapa(2);
}

// leiloeiro que mostra a disputa no site (VIP): o leilão já vem do link, só confirmar
function mostrarLeilaoDoSite() {
  const v = video;
  $('#w2pergunta').textContent = 'Abrir este leilão?';
  $('#w2ajuda').textContent = 'O painel segue o site do leiloeiro (lote, lance e "dou-lhe" a cada poucos segundos) e usa a análise do banco.';
  $('#w2video').innerHTML = `<div><div><b>${esc(v.titulo)}</b></div>
    <div class="peq mut">${esc(v.leiloeiro_titulo)} · ${v.total ? v.total + ' lotes · ' : ''}${v.ao_vivo ? `ao vivo agora${v.lote_agora ? ' · lote ' + v.lote_agora + ' em disputa' : ''}` : v.aviso ? 'sem dados ainda' : 'ainda não começou'}</div>
    <div class="xpeq mut2">${v.ja_no_banco ? 'já está no banco' : 'os lotes serão importados agora (leva 1 a 2 minutos)'}</div>
    ${v.aviso ? `<div class="peq" style="margin-top:6px">⚠ ${esc(v.aviso)}</div>` : ''}</div>`;
  $('#w2lista').innerHTML = ''; $('#w2outro').hidden = true;
  escolhido = 'site'; $('#w2ok').disabled = false;
}

function mostrarLeiloes() {
  const v = video;
  $('#w2pergunta').textContent = 'De qual leilão é este vídeo?';
  $('#w2ajuda').textContent = 'O painel usa a análise que está no banco para esse leilão.';
  $('#w2video').innerHTML = `${v.miniatura ? `<img src="${esc(v.miniatura)}" alt="">` : ''}
    <div><div><b>${esc(v.titulo || v.video)}</b></div>
    <div class="peq mut">${esc(v.canal || '')}${v.duracao ? ' · ' + dur(v.duracao) : ''} · ${v.ao_vivo ? 'ao vivo agora' : 'gravado'}</div></div>`;
  const ls = v.leiloes || [];
  escolhido = v.sugerido ? String(v.sugerido) : (ls.length === 1 ? String(ls[0].id) : null);
  $('#w2lista').innerHTML = ls.map(l => `<label class="escolha" data-id="${l.id}">
      <input type="radio" name="leilao" value="${l.id}">
      <div><div class="nome">${esc(l.nome || 'Leilão ' + l.id)}</div>
        <div class="xpeq mut">${l.lotes ? `${l.lotes} lotes · ${l.analisados} analisados` : 'lotes ainda não importados'}</div></div>
      <div class="dir xpeq mut">${esc(dataBR(l.data))}${String(l.id) === String(v.sugerido) ? '<br>mesma data do vídeo' : ''}</div></label>`).join('')
    + `<label class="escolha" data-id="outro"><input type="radio" name="leilao" value="outro">
      <div><div class="nome">Outro leilão</div><div class="xpeq mut">colar o link da Freitas</div></div></label>`;
  marcar();
}

function marcar() {
  document.querySelectorAll('.escolha').forEach(e => { const on = e.dataset.id === escolhido; e.classList.toggle('on', on); e.querySelector('input').checked = on; });
  $('#w2outro').hidden = escolhido !== 'outro';
  const pronto = escolhido && (escolhido !== 'outro' || /leil[aã]oId=\d+/i.test($('#w2link').value));
  $('#w2ok').disabled = !pronto;
  if (escolhido === 'outro') $('#w2link').focus();
}

async function confirmar() {
  $('#w2ok').disabled = true; $('#w2msg').innerHTML = '<span class="mut">Abrindo…</span>';
  const corpo = escolhido === 'site' ? { link: video.link } : escolhido === 'outro' ? { video: video.video, link: $('#w2link').value.trim() } : { video: video.video, leilao: escolhido };
  let d;
  try { d = await api('/api/video/abrir', { method: 'POST', body: JSON.stringify(corpo) }); } catch (e) { d = { erro: 'sem conexão com o servidor do painel' }; }
  if (d.erro) { $('#w2msg').innerHTML = `<span class="erro">${esc(d.erro)}</span>`; $('#w2ok').disabled = false; return; }
  $('#w2msg').textContent = '';
  aoAbrir({ video: d.video, leilao: d.leilao, nome: d.nome, ao_vivo: d.ao_vivo, fonte: d.fonte || 'video', t: 0 });
}

export function abrirAssistente(cb) {
  aoAbrir = cb; video = null; escolhido = null; document.title = 'Leilão';
  $('#painel').hidden = true; $('#assistente').hidden = false;
  $('#w1link').value = ''; $('#w1msg').textContent = ''; $('#w2msg').textContent = '';
  etapa(1);
}

$('#w1form').onsubmit = e => { e.preventDefault(); const l = $('#w1link').value.trim(); if (l) conferir('/api/video/conferir?link=' + encodeURIComponent(l)); };
$('#w1live').onclick = e => { e.preventDefault(); conferir('/api/video/live_do_canal'); };
$('#w2lista').onchange = e => { escolhido = e.target.value; marcar(); };
$('#w2link').oninput = marcar;
$('#w2voltar').onclick = () => etapa(1);
$('#w2ok').onclick = confirmar;
